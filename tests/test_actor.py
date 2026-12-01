import csv
import json
import ssl
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from src.main import (
    DEFAULT_PRODUCT_URLS,
    _build_shopify_endpoints,
    _extract_jsonld_and_meta,
    _normalize_availability,
    _parse_price,
    analyze_with_gemini,
    build_fallback_merchandising_analysis,
    calculate_price_comparison,
    fetch_competitor_product,
    main,
)


def _make_mock_client(handler):
    """Build an httpx.AsyncClient backed by a custom MockTransport handler."""
    transport = httpx.MockTransport(handler)
    return httpx.AsyncClient(transport=transport, timeout=5.0, follow_redirects=True)


# ---------------------------------------------------------------------------
# Normal Cases (正常系)
# ---------------------------------------------------------------------------


def test_parse_price_and_availability_helpers():
    assert _parse_price("$1,299.99") == 1299.99
    assert _parse_price("129,99 €") == 129.99
    assert _parse_price("¥4,980") == 4980.0
    assert _parse_price(98) == 98.0
    assert _parse_price("N/A") is None
    assert _parse_price(True) is None

    assert _normalize_availability("https://schema.org/InStock") == "IN_STOCK"
    assert _normalize_availability("https://schema.org/OutOfStock") == "OUT_OF_STOCK"
    assert _normalize_availability("Sold Out") == "OUT_OF_STOCK"
    assert _normalize_availability("Unavailable") == "OUT_OF_STOCK"
    assert _normalize_availability("LimitedAvailability") == "IN_STOCK"
    assert _normalize_availability("") is None


def test_build_shopify_endpoints_validation():
    j_url, js_url = _build_shopify_endpoints("https://shop.example.com/products/tree-runner?variant=123")
    assert j_url == "https://shop.example.com/products/tree-runner.json"
    assert js_url == "https://shop.example.com/products/tree-runner.js"

    assert _build_shopify_endpoints("https://shop.example.com/about") == (None, None)
    assert _build_shopify_endpoints("not-a-valid-url") == (None, None)
    assert _build_shopify_endpoints("") == (None, None)


def test_calculate_price_comparison():
    cheaper = calculate_price_comparison(90.0, 100.0)
    assert cheaper["priceDiff"] == -10.0
    assert cheaper["priceDiffPercent"] == -10.0
    assert cheaper["pricePosition"] == "COMPETITOR_CHEAPER"

    higher = calculate_price_comparison(120.0, 100.0)
    assert higher["priceDiff"] == 20.0
    assert higher["priceDiffPercent"] == 20.0
    assert higher["pricePosition"] == "COMPETITOR_HIGHER"

    equal = calculate_price_comparison(100.0, 100.0)
    assert equal["priceDiff"] == 0.0
    assert equal["pricePosition"] == "EQUAL"

    unknown = calculate_price_comparison(None, 100.0)
    assert unknown["priceDiff"] is None
    assert unknown["pricePosition"] == "UNKNOWN"


@pytest.mark.asyncio
async def test_fetch_shopify_product_success():
    shopify_json = {
        "product": {
            "title": "Tree Runner Go",
            "vendor": "Allbirds",
            "variants": [
                {"price": "110.00", "compare_at_price": "125.00", "sku": "TRG-01"},
                {"price": "98.00", "compare_at_price": "125.00", "sku": "TRG-02"},
            ],
        }
    }
    shopify_js = {
        "title": "Tree Runner Go",
        "vendor": "Allbirds",
        "price": 9800,
        "available": True,
    }
    html = """
    <html>
      <head>
        <script type="application/ld+json">
          {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "Tree Runner Go",
            "offers": {
              "@type": "Offer",
              "price": "98.00",
              "priceCurrency": "USD",
              "availability": "https://schema.org/InStock"
            }
          }
        </script>
      </head>
      <body>
        <div class="banner">Free shipping on orders over $75</div>
      </body>
    </html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(".json"):
            return httpx.Response(200, json=shopify_json)
        if request.url.path.endswith(".js"):
            return httpx.Response(200, json=shopify_js)
        return httpx.Response(200, text=html)

    async with _make_mock_client(handler) as client:
        result = await fetch_competitor_product(
            client, "https://allbirds.example.com/products/tree-runner-go"
        )

    assert result["productName"] == "Tree Runner Go"
    assert result["brand"] == "Allbirds"
    assert result["competitorPrice"] == 98.0
    assert result["compareAtPrice"] == 125.0
    assert result["currency"] == "USD"
    assert result["stockStatus"] == "IN_STOCK"
    assert result["freeShippingCondition"] == "Free shipping on orders over $75"
    assert "shopify_json" in result["extractionSources"]
    assert "json_ld" in result["extractionSources"]


@pytest.mark.asyncio
async def test_fetch_japanese_jsonld_out_of_stock_product():
    html = """
    <html>
      <head>
        <script type="application/ld+json">
          {
            "@context": "https://schema.org",
            "@graph": [
              {
                "@type": "Product",
                "name": "オーガニック抹茶ラテ 200g",
                "brand": {"@type": "Brand", "name": "Kyoto Tea Co."},
                "sku": "MATCHA-200",
                "offers": {
                  "@type": "Offer",
                  "price": "2480",
                  "priceCurrency": "JPY",
                  "availability": "https://schema.org/OutOfStock"
                }
              }
            ]
          }
        </script>
      </head>
      <body>
        <p>5,000円以上で送料無料でお届けします。</p>
      </body>
    </html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html)

    async with _make_mock_client(handler) as client:
        result = await fetch_competitor_product(client, "https://kyoto-tea.example.jp/item/matcha-200")

    assert result["productName"] == "オーガニック抹茶ラテ 200g"
    assert result["brand"] == "Kyoto Tea Co."
    assert result["competitorPrice"] == 2480.0
    assert result["currency"] == "JPY"
    assert result["stockStatus"] == "OUT_OF_STOCK"
    assert "5,000円以上で送料無料" in result["freeShippingCondition"]


@pytest.mark.asyncio
async def test_analyze_with_gemini_retry_and_fallback():
    mock_client = MagicMock()
    expected = {
        "recommendedAction": "LOWER_PRICE",
        "urgencyLevel": "HIGH",
        "merchandisingProposal": "Match competitor price immediately.",
        "slackAlertMessage": "*Alert:* Competitor dropped price.",
    }
    mock_response = MagicMock()
    mock_response.text = json.dumps(expected)

    # First model returns 404, second succeeds
    mock_client.aio.models.generate_content = AsyncMock(
        side_effect=[RuntimeError("404 NOT_FOUND"), mock_response]
    )

    result = await analyze_with_gemini(
        mock_client,
        {"productName": "Test", "competitorPrice": 80.0},
        ["old-model", "gemini-2.5-flash"],
    )
    assert result == expected


# ---------------------------------------------------------------------------
# Error Resilience Cases (異常系: 存在しないURL / タイムアウト / SSLエラー / URL欠損)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_error_resilience_missing_and_invalid_urls():
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("HTTP should not be called for invalid/missing URLs")

    async with _make_mock_client(handler) as client:
        for bad_url in ["", "   ", None, "not-a-url", "ftp://example.com/item", {"url": ""}]:
            res = await fetch_competitor_product(client, bad_url)
            assert res["productName"] == ""
            assert res["competitorPrice"] is None
            assert res["stockStatus"] == "UNKNOWN"
            assert res["freeShippingCondition"] == "UNKNOWN"
            assert res["extractionSources"] == []
            assert len(res["extractionErrors"]) >= 1


@pytest.mark.asyncio
async def test_error_resilience_nonexistent_url_dns_and_404():
    def handler(request: httpx.Request) -> httpx.Response:
        if "nonexistent" in str(request.url):
            raise httpx.ConnectError("Name or service not known", request=request)
        return httpx.Response(404, text="Not Found")

    async with _make_mock_client(handler) as client:
        dns_res = await fetch_competitor_product(
            client, "https://nonexistent-store.invalid/products/ghost"
        )
        not_found_res = await fetch_competitor_product(
            client, "https://shop.example.com/products/deleted-item"
        )

    for res in (dns_res, not_found_res):
        assert res["productName"] == ""
        assert res["competitorPrice"] is None
        assert res["stockStatus"] == "UNKNOWN"
        assert res["freeShippingCondition"] == "UNKNOWN"
        assert res["extractionSources"] == []
        assert len(res["extractionErrors"]) >= 1


@pytest.mark.asyncio
async def test_error_resilience_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out reading response", request=request)

    async with _make_mock_client(handler) as client:
        res = await fetch_competitor_product(client, "https://slow-shop.example.com/products/item")

    assert res["productName"] == ""
    assert res["competitorPrice"] is None
    assert res["stockStatus"] == "UNKNOWN"
    assert res["freeShippingCondition"] == "UNKNOWN"
    assert any("Timeout error" in err for err in res["extractionErrors"])


@pytest.mark.asyncio
async def test_error_resilience_ssl_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(
            "SSL: CERTIFICATE_VERIFY_FAILED",
            request=request,
        ) from ssl.SSLCertVerificationError("certificate has expired")

    async with _make_mock_client(handler) as client:
        res = await fetch_competitor_product(client, "https://expired-ssl.example.com/products/item")

    assert res["productName"] == ""
    assert res["competitorPrice"] is None
    assert res["stockStatus"] == "UNKNOWN"
    assert res["freeShippingCondition"] == "UNKNOWN"
    assert any("SSL error" in err for err in res["extractionErrors"])


def test_malformed_jsonld_and_heterogeneous_types():
    broken_html = """
    <html>
      <head>
        <script type="application/ld+json">{ invalid json !!!</script>
        <script type="application/ld+json">
          {
            "@type": "Product",
            "name": ["Fallback Name From List"],
            "brand": [{"name": "Nested Brand"}],
            "offers": "unexpected-string-offer"
          }
        </script>
      </head>
      <body>No shipping text here.</body>
    </html>
    """
    parsed = _extract_jsonld_and_meta(broken_html)
    assert parsed["productName"] == "Fallback Name From List"
    assert parsed["brand"] == "Nested Brand"
    assert parsed["price"] is None
    assert parsed["stockStatus"] is None


@pytest.mark.asyncio
async def test_main_mixed_batch_survives_all_errors():
    """Verify full Actor main() completes cleanly when valid & broken URLs are mixed."""
    pushed_records: list[dict] = []
    charged_calls: list[tuple[str, int]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if "good-shop.example.com" in url_str:
            if request.url.path.endswith(".json"):
                return httpx.Response(
                    200,
                    json={
                        "product": {
                            "title": "Good Product",
                            "vendor": "GoodBrand",
                            "variants": [{"price": "85.00", "available": True, "sku": "GP-1"}],
                        }
                    },
                )
            return httpx.Response(
                200,
                text="<html><body>Free shipping on orders over $50</body></html>",
            )
        if "timeout.example.com" in url_str:
            raise httpx.ConnectTimeout("Connection timed out", request=request)
        if "bad-ssl.example.com" in url_str:
            raise ssl.SSLError("SSL handshake failed")
        if "404.example.com" in url_str:
            return httpx.Response(404, text="Not Found")
        raise httpx.ConnectError("DNS lookup failed", request=request)

    mock_input = {
        "productUrls": [
            "https://good-shop.example.com/products/good-item",
            "https://nonexistent.invalid/products/missing",
            "https://timeout.example.com/products/slow",
            "https://bad-ssl.example.com/products/ssl-broken",
            "",  # Missing / no website URL entry
            "https://404.example.com/products/gone",
        ],
        "ourBaselinePrice": 100,
    }

    mock_transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient

    def patched_async_client(*args, **kwargs):
        kwargs["transport"] = mock_transport
        return real_async_client(*args, **kwargs)

    class DummyActor:
        log = MagicMock()

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get_input(self):
            return mock_input

        async def push_data(self, record: dict) -> None:
            pushed_records.append(record)

        async def charge(self, *, event_name: str, count: int = 1) -> None:
            charged_calls.append((event_name, count))

    with (
        patch("src.main.Actor", new=DummyActor()),
        patch("src.main.httpx.AsyncClient", side_effect=patched_async_client),
    ):
        await main()

    assert len(pushed_records) == 6
    # Only the 1 successfully extracted product should be charged
    assert charged_calls == [("product-analyzed", 1)]

    by_url = {r["url"]: r for r in pushed_records}

    good = by_url["https://good-shop.example.com/products/good-item"]
    assert good["productName"] == "Good Product"
    assert good["competitorPrice"] == 85.0
    assert good["priceDiff"] == -15.0
    assert good["stockStatus"] == "IN_STOCK"
    assert good["recommendedAction"] == "LOWER_PRICE"

    for failed_url in [
        "https://nonexistent.invalid/products/missing",
        "https://timeout.example.com/products/slow",
        "https://bad-ssl.example.com/products/ssl-broken",
        "",
        "https://404.example.com/products/gone",
    ]:
        rec = by_url[failed_url]
        assert rec["productName"] == ""
        assert rec["competitorPrice"] is None
        assert rec["stockStatus"] == "UNKNOWN"
        assert rec["freeShippingCondition"] == "UNKNOWN"
        assert rec["pricePosition"] == "UNKNOWN"
        assert rec["aiAnalysisMode"] == "SkippedOnError"
        assert "None " not in rec["slackAlertMessage"]


def test_fallback_analysis_never_prints_none_price():
    snapshot = {
        "url": "https://broken.invalid/products/x",
        "productName": "",
        "competitorPrice": None,
        "ourBaselinePrice": 100.0,
        "priceDiff": None,
        "priceDiffPercent": None,
        "currency": "",
        "stockStatus": "UNKNOWN",
        "freeShippingCondition": "UNKNOWN",
    }
    res = build_fallback_merchandising_analysis(snapshot)
    assert res["recommendedAction"] == "HOLD_PRICE"
    assert "None" not in res["slackAlertMessage"]
    assert "UNKNOWN" in res["slackAlertMessage"]


def test_sample_csv_generation_has_utf8_bom_and_10_rows(tmp_path: Path):
    from scripts.generate_samples import CSV_COLUMNS, generate_sample_csvs

    jp_path, en_path = generate_sample_csvs(output_dir=tmp_path)

    for csv_path in (jp_path, en_path):
        raw_bytes = csv_path.read_bytes()
        assert raw_bytes.startswith(b"\xef\xbb\xbf"), f"{csv_path.name} must start with UTF-8 BOM"

        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            assert reader.fieldnames == CSV_COLUMNS
            rows = list(reader)
            assert len(rows) == 10
            assert all(row["productName"] for row in rows)
            assert all(row["stockStatus"] in ("IN_STOCK", "OUT_OF_STOCK") for row in rows)
            assert all(row["slackAlertMessage"] for row in rows)


def _run_main_with_mock_http(mock_input: dict, handler):
    """Run main() with a mocked Actor and httpx transport, returning (pushed_records, charged_calls)."""
    pushed_records: list[dict] = []
    charged_calls: list[tuple[str, int]] = []
    mock_transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient

    def patched_async_client(*args, **kwargs):
        kwargs["transport"] = mock_transport
        return real_async_client(*args, **kwargs)

    class DummyActor:
        log = MagicMock()

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def get_input(self):
            return mock_input

        async def push_data(self, record: dict) -> None:
            pushed_records.append(record)

        async def charge(self, *, event_name: str, count: int = 1) -> None:
            charged_calls.append((event_name, count))

    return pushed_records, charged_calls, DummyActor(), patched_async_client


def test_default_url_is_logitech_and_not_shopify_endpoint():
    assert DEFAULT_PRODUCT_URLS == ["https://www.logitech.com/en-us/shop/p/mx-master-3s"]
    assert _build_shopify_endpoints(DEFAULT_PRODUCT_URLS[0]) == (None, None)


@pytest.mark.asyncio
async def test_main_prefill_default_url_fallback_is_non_charged():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="Too Many Requests")

    mock_input = {
        "productUrls": [DEFAULT_PRODUCT_URLS[0]],
        "ourBaselinePrice": 100,
    }
    pushed_records, charged_calls, dummy_actor, patched_client = _run_main_with_mock_http(
        mock_input, handler
    )
    with (
        patch("src.main.Actor", new=dummy_actor),
        patch("src.main.httpx.AsyncClient", side_effect=patched_client),
    ):
        await main()

    assert len(pushed_records) == 1
    rec = pushed_records[0]
    assert rec["isDemoData"] is True
    assert rec["extractionSources"] == ["demo_fallback"]
    assert rec["brand"] == "Logitech"
    assert rec["competitorPrice"] == 89.99
    assert rec["stockStatus"] == "IN_STOCK"
    assert charged_calls == []


@pytest.mark.asyncio
async def test_main_empty_input_default_url_fallback_is_non_charged():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="Too Many Requests")

    pushed_records, charged_calls, dummy_actor, patched_client = _run_main_with_mock_http(
        {}, handler
    )
    with (
        patch("src.main.Actor", new=dummy_actor),
        patch("src.main.httpx.AsyncClient", side_effect=patched_client),
    ):
        await main()

    assert len(pushed_records) == 1
    assert pushed_records[0]["isDemoData"] is True
    assert charged_calls == []


@pytest.mark.asyncio
async def test_main_prefill_default_url_live_success_charges_once():
    html = """
    <html>
      <head>
        <script type="application/ld+json">
          {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "MX Master 3S Bluetooth Edition",
            "brand": {"@type": "Brand", "name": "Logitech"},
            "offers": {
              "@type": "Offer",
              "price": "89.99",
              "priceCurrency": "USD",
              "availability": "https://schema.org/InStock"
            }
          }
        </script>
      </head>
      <body><div>Free shipping</div></body>
    </html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html)

    mock_input = {
        "productUrls": [DEFAULT_PRODUCT_URLS[0]],
        "ourBaselinePrice": 100,
    }
    pushed_records, charged_calls, dummy_actor, patched_client = _run_main_with_mock_http(
        mock_input, handler
    )
    with (
        patch("src.main.Actor", new=dummy_actor),
        patch("src.main.httpx.AsyncClient", side_effect=patched_client),
    ):
        await main()

    assert len(pushed_records) == 1
    rec = pushed_records[0]
    assert "isDemoData" not in rec
    assert rec["extractionSources"] == ["json_ld"]
    assert rec["extractionErrors"] == []
    assert rec["competitorPrice"] == 89.99
    assert rec["recommendedAction"] == "LOWER_PRICE"
    assert rec["urgencyLevel"] == "HIGH"
    assert charged_calls == [("product-analyzed", 1)]


@pytest.mark.asyncio
async def test_main_mixed_default_and_custom_url_does_not_trigger_demo_fallback():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="Too Many Requests")

    mock_input = {
        "productUrls": [
            DEFAULT_PRODUCT_URLS[0],
            "https://custom.example.com/item",
        ],
        "ourBaselinePrice": 100,
    }
    pushed_records, charged_calls, dummy_actor, patched_client = _run_main_with_mock_http(
        mock_input, handler
    )
    with (
        patch("src.main.Actor", new=dummy_actor),
        patch("src.main.httpx.AsyncClient", side_effect=patched_client),
    ):
        await main()

    assert len(pushed_records) == 2
    assert all("isDemoData" not in r for r in pushed_records)
    assert all(r["aiAnalysisMode"] == "SkippedOnError" for r in pushed_records)
    assert all(r["stockStatus"] == "UNKNOWN" for r in pushed_records)
    assert charged_calls == []
