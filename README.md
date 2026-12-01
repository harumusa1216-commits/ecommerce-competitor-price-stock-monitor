# E-Commerce Competitor Price & Stock Monitor (Shopify + JSON-LD + AI Alerts)

No API key required for price & stock tracking. Leave the default Logitech MX Master 3S URL and click Start to verify output in under 15 seconds (`~$0.002` per URL).

Track competitor prices, stock changes (`IN_STOCK` / `OUT_OF_STOCK`), and free-shipping thresholds across Shopify and Schema.org JSON-LD product pages using lightweight HTTP requests—no headless browser needed.

- **Pricing & Quick-Test Cost:** `$2.00 / 1,000 products` (`~$0.002` per URL; a 10-URL batch costs about `$0.02`, easily covered by Apify's `$5` monthly free credit).
- **Zero-Setup Default Test:** Leave `geminiApiKey` blank and click **Start** to run with the built-in rule-based recommendation engine.
- **No Charge on Failures:** Unreachable, timed-out, or blocked URLs are logged as `UNKNOWN` and **never charged**.

## Quick Output Preview

| Product (`productName`) | Price | Stock (`stockStatus`) | Shipping | Action (`recommendedAction`) |
| :--- | :--- | :--- | :--- | :--- |
| MX Master 3S Bluetooth Edition | `$89.99` (`-10.01%`) | `IN_STOCK` | Free shipping | `LOWER_PRICE` |
| Wireless Earbuds Pro | `$79.00` (`-15.0%`) | `OUT_OF_STOCK` | Free shipping on orders over $50 | `CAPTURE_OUT_OF_STOCK_DEMAND` |

## Sample Output (1 Dataset Record)

```json
{
  "url": "https://www.logitech.com/en-us/shop/p/mx-master-3s",
  "productName": "MX Master 3S Bluetooth Edition",
  "brand": "Logitech",
  "competitorPrice": 89.99,
  "compareAtPrice": null,
  "currency": "USD",
  "stockStatus": "IN_STOCK",
  "freeShippingCondition": "Free shipping",
  "sku": "",
  "variantCount": null,
  "extractionSources": ["json_ld"],
  "extractionErrors": [],
  "ourBaselinePrice": 100.0,
  "priceDiff": -10.01,
  "priceDiffPercent": -10.01,
  "pricePosition": "COMPETITOR_CHEAPER",
  "recommendedAction": "LOWER_PRICE",
  "urgencyLevel": "HIGH",
  "merchandisingProposal": "Competitor 'MX Master 3S Bluetooth Edition' is priced at 89.99 USD (-10.01 USD (-10.01%) vs our 100 USD baseline) with 'Free shipping'. Consider a targeted price match or value bundle to protect conversion.",
  "slackAlertMessage": "*Competitor Price & Stock Alert* [HIGH]\n• *Product:* MX Master 3S Bluetooth Edition\n• *Competitor Price:* 89.99 USD (vs Baseline 100 USD: -10.01 USD (-10.01%))\n• *Stock:* `IN_STOCK` | *Shipping:* Free shipping\n• *Recommended Action:* `LOWER_PRICE` — Competitor 'MX Master 3S Bluetooth Edition' is priced at 89.99 USD (-10.01 USD (-10.01%) vs our 100 USD baseline) with 'Free shipping'. Consider a targeted price match or value bundle to protect conversion.\n• *URL:* https://www.logitech.com/en-us/shop/p/mx-master-3s",
  "aiAnalysisMode": "RuleBasedFallback",
  "checkedAt": "2026-12-02T01:30:00+00:00"
}
```

---

## Key Features

1. **Dual-Engine Product Extraction (Shopify JSON + Schema.org JSON-LD)**
   - **Shopify `/products/*.json` (and `.js` availability fallback)**: Queries Shopify product JSON endpoints directly for product title, brand, SKU, variant count, price, `compareAtPrice`, and stock status.
   - **Schema.org JSON-LD (`Product` / `Offer` / `AggregateOffer`) + OpenGraph Fallback**: Supports non-Shopify stores by parsing `<script type="application/ld+json">` blocks and meta tags.
2. **Accurate Stock & Free Shipping Detection**
   - Normalizes availability into `IN_STOCK`, `OUT_OF_STOCK`, or `UNKNOWN`.
   - Extracts free-shipping conditions from JSON-LD `OfferShippingDetails` and English/Japanese storefront banners (e.g., `"Free shipping on orders over $75"`, `"5,000円以上で送料無料"`).
3. **Baseline Price Gap Calculation**
   - Compares each competitor's live price against your `ourBaselinePrice` and outputs `priceDiff`, `priceDiffPercent`, and `pricePosition` (`COMPETITOR_CHEAPER`, `COMPETITOR_HIGHER`, `EQUAL`, `UNKNOWN`).
4. **Actionable Recommendations & Slack Alerts (Optional Gemini 2.5 Flash)**
   - Works out of the box with deterministic rule-based alerts (`RuleBasedFallback`), or pass a `geminiApiKey` to generate tailored proposals via `gemini-2.5-flash`.
5. **Fast, Low-Cost, Browserless Architecture**
   - Runs purely on async `httpx` requests without launching headless browsers, keeping compute cost minimal.

---

## Input Parameters

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `productUrls` | `string[]` | `["https://www.logitech.com/en-us/shop/p/mx-master-3s"]` | List of competitor product URLs (Shopify `/products/*` or any JSON-LD store). |
| `ourBaselinePrice` | `integer` | `100` | Your baseline product price for computing `priceDiff` and `priceDiffPercent`. |
| `geminiApiKey` | `string` (secret) | `""` | Optional (only needed for AI merchandising alerts — leave blank for price & stock tracking). |
| `geminiModel` | `string` | `""` | Optional Gemini model override (defaults to `gemini-2.5-flash`). |

---

## Pricing (Pay-Per-Event)

- **`product-analyzed`** (`$2.00 / 1,000 products`, `count=1`): Charged once per product URL successfully analyzed and pushed to the dataset. Failed, unreachable, or missing URLs are recorded as `UNKNOWN` without charging.

---

## Integration with Slack, n8n, Make, and AI Agents (MCP)

1. **Automated Slack Alerts (n8n / Make)**
   - Schedule this Actor daily or hourly via Apify Schedules or n8n's Apify node.
   - Filter items where `urgencyLevel == "HIGH"` (e.g., `OUT_OF_STOCK` or major price undercut) and forward `slackAlertMessage` straight to a Slack Incoming Webhook.
2. **AI Agent Integration (Apify MCP)**
   - Connect via `https://mcp.apify.com` so your AI merchandising assistant can inspect live competitor prices, stockouts, and shipping offers on demand.
