"""Generate realistic sales showcase CSV samples (UTF-8 with BOM for Excel).

Produces:
  - sample_jp.csv: 10 Japanese e-commerce competitor product snapshots
  - sample_en.csv: 10 English-market e-commerce competitor product snapshots

Runs completely offline with zero external API charges by feeding curated
product snapshots through the Actor's real price-comparison and merchandising
analysis logic.
"""

from __future__ import annotations

import csv
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Ensure project root is importable when executed as `python scripts/generate_samples.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.main import build_fallback_merchandising_analysis, calculate_price_comparison

CSV_COLUMNS = [
    "url",
    "productName",
    "brand",
    "competitorPrice",
    "compareAtPrice",
    "currency",
    "ourBaselinePrice",
    "priceDiff",
    "priceDiffPercent",
    "pricePosition",
    "stockStatus",
    "freeShippingCondition",
    "sku",
    "variantCount",
    "extractionSources",
    "recommendedAction",
    "urgencyLevel",
    "merchandisingProposal",
    "slackAlertMessage",
    "aiAnalysisMode",
    "checkedAt",
]

JP_RAW_SAMPLES: list[dict[str, Any]] = [
    {
        "url": "https://aoyama-skincare.example.jp/products/vitamin-c-serum-30ml",
        "productName": "高濃度ビタミンC美容液 30mL",
        "brand": "Aoyama Botanicals",
        "competitorPrice": 4480.0,
        "compareAtPrice": 5200.0,
        "currency": "JPY",
        "ourBaselinePrice": 4980.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "5,000円以上で送料無料",
        "sku": "AB-VC30",
        "variantCount": 2,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://kyoto-roasters.example.jp/products/specialty-drip-box-20",
        "productName": "スペシャルティ ドリップコーヒー 20袋ギフトBOX",
        "brand": "Kyoto Roasters",
        "competitorPrice": 3240.0,
        "compareAtPrice": 3600.0,
        "currency": "JPY",
        "ourBaselinePrice": 3500.0,
        "stockStatus": "OUT_OF_STOCK",
        "freeShippingCondition": "3,980円以上で送料無料",
        "sku": "KR-DRIP20",
        "variantCount": 3,
        "extractionSources": ["shopify_json", "shopify_js", "json_ld"],
    },
    {
        "url": "https://shibuya-wear.example.jp/products/heavyweight-cotton-hoodie",
        "productName": "ヘビーウェイト オーガニックコットン パーカー",
        "brand": "SHIBUYA LAB",
        "competitorPrice": 11800.0,
        "compareAtPrice": 13200.0,
        "currency": "JPY",
        "ourBaselinePrice": 9800.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "10,000円以上で送料無料",
        "sku": "SL-HD-BLK-L",
        "variantCount": 12,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://tokyo-wellness.example.jp/products/whey-protein-matcha-1kg",
        "productName": "グラスフェッド ホエイプロテイン 宇治抹茶味 1kg",
        "brand": "Tokyo Wellness Lab",
        "competitorPrice": 4180.0,
        "compareAtPrice": 4800.0,
        "currency": "JPY",
        "ourBaselinePrice": 4980.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "全品送料無料",
        "sku": "TWL-PRO-MAT1K",
        "variantCount": 5,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://kobe-craft.example.jp/products/titanium-vacuum-tumbler-450",
        "productName": "真空断熱チタンタンブラー 450mL",
        "brand": "Kobe Craft Works",
        "competitorPrice": 6600.0,
        "compareAtPrice": None,
        "currency": "JPY",
        "ourBaselinePrice": 6600.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "8,000円以上で送料無料",
        "sku": "KCW-TI450",
        "variantCount": 4,
        "extractionSources": ["json_ld"],
    },
    {
        "url": "https://ginza-home.example.jp/products/imabari-organic-bath-towel",
        "productName": "今治オーガニックコットン バスタオル 2枚セット",
        "brand": "Ginza Living",
        "competitorPrice": 5940.0,
        "compareAtPrice": 6600.0,
        "currency": "JPY",
        "ourBaselinePrice": 5500.0,
        "stockStatus": "OUT_OF_STOCK",
        "freeShippingCondition": "5,500円以上で送料無料",
        "sku": "GL-IMABARI-2P",
        "variantCount": 6,
        "extractionSources": ["shopify_json", "shopify_js", "json_ld"],
    },
    {
        "url": "https://minimal-desk.example.jp/products/aluminum-laptop-stand-pro",
        "productName": "CNC削り出し アルミノートPCスタンド Pro",
        "brand": "MinimalDesk JP",
        "competitorPrice": 5480.0,
        "compareAtPrice": 6980.0,
        "currency": "JPY",
        "ourBaselinePrice": 6480.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "送料無料",
        "sku": "MD-STND-SLV",
        "variantCount": 2,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://kamakura-aroma.example.jp/products/hinoki-diffuser-200ml",
        "productName": "吉野ヒノキ天然精油 リードディフューザー 200mL",
        "brand": "Kamakura Scent",
        "competitorPrice": 5280.0,
        "compareAtPrice": None,
        "currency": "JPY",
        "ourBaselinePrice": 4400.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "6,000円以上で送料無料",
        "sku": "KS-HNK-200",
        "variantCount": 3,
        "extractionSources": ["json_ld"],
    },
    {
        "url": "https://sapporo-outdoor.example.jp/products/ultralight-folding-chair",
        "productName": "ウルトラライト 折りたたみキャンプチェア 680g",
        "brand": "NorthPeak Gear",
        "competitorPrice": 7980.0,
        "compareAtPrice": 8900.0,
        "currency": "JPY",
        "ourBaselinePrice": 8500.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "10,000円以上で送料無料",
        "sku": "NPG-CHR-680",
        "variantCount": 4,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://fukuoka-pet.example.jp/products/grain-free-dog-treats-pack",
        "productName": "国産無添加 鹿肉ジャーキー 3袋まとめ買いセット",
        "brand": "Hakata Pet Kitchen",
        "competitorPrice": 2980.0,
        "compareAtPrice": 3300.0,
        "currency": "JPY",
        "ourBaselinePrice": 3480.0,
        "stockStatus": "OUT_OF_STOCK",
        "freeShippingCondition": "3,000円以上で送料無料",
        "sku": "HPK-VEN-3P",
        "variantCount": 2,
        "extractionSources": ["shopify_json", "shopify_js", "json_ld"],
    },
]

EN_RAW_SAMPLES: list[dict[str, Any]] = [
    {
        "url": "https://allbirds.example.com/products/mens-tree-runners",
        "productName": "Men's Tree Runners",
        "brand": "Allbirds",
        "competitorPrice": 98.0,
        "compareAtPrice": 110.0,
        "currency": "USD",
        "ourBaselinePrice": 100.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "Free shipping on orders over $75",
        "sku": "AB-MTR-BLK10",
        "variantCount": 14,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://hydrogear.example.com/products/insulated-flask-32oz",
        "productName": "Wide Mouth Insulated Flask 32 oz",
        "brand": "HydroGear",
        "competitorPrice": 39.95,
        "compareAtPrice": 44.95,
        "currency": "USD",
        "ourBaselinePrice": 45.0,
        "stockStatus": "OUT_OF_STOCK",
        "freeShippingCondition": "Free shipping on orders over $50",
        "sku": "HG-FLK-32-OBS",
        "variantCount": 9,
        "extractionSources": ["shopify_json", "shopify_js", "json_ld"],
    },
    {
        "url": "https://fellow-brew.example.com/products/stagg-ekg-electric-kettle",
        "productName": "Precision Pour-Over Electric Kettle 0.9L",
        "brand": "FellowBrew",
        "competitorPrice": 195.0,
        "compareAtPrice": None,
        "currency": "USD",
        "ourBaselinePrice": 165.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "Free standard shipping on all orders",
        "sku": "FB-EKG-MATBLK",
        "variantCount": 4,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://peakpack.example.com/products/everyday-travel-backpack-20l",
        "productName": "Everyday Travel Backpack 20L",
        "brand": "PeakPack",
        "competitorPrice": 219.0,
        "compareAtPrice": 259.0,
        "currency": "USD",
        "ourBaselinePrice": 250.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "Free shipping on orders over $99",
        "sku": "PP-BP20-ASH",
        "variantCount": 5,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://glowlab.example.com/products/niacinamide-barrier-cream",
        "productName": "Niacinamide 10% Barrier Repair Cream 50ml",
        "brand": "GlowLab Skincare",
        "competitorPrice": 38.0,
        "compareAtPrice": 42.0,
        "currency": "USD",
        "ourBaselinePrice": 38.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "Free shipping on orders over $40",
        "sku": "GL-NBC-50",
        "variantCount": 2,
        "extractionSources": ["json_ld"],
    },
    {
        "url": "https://ergodesk.example.com/products/dual-motor-standing-desk-frame",
        "productName": "Dual-Motor Standing Desk Frame Pro",
        "brand": "ErgoDesk Studio",
        "competitorPrice": 349.0,
        "compareAtPrice": 429.0,
        "currency": "USD",
        "ourBaselinePrice": 399.0,
        "stockStatus": "OUT_OF_STOCK",
        "freeShippingCondition": "Free US shipping",
        "sku": "ED-FRM-PRO-BLK",
        "variantCount": 3,
        "extractionSources": ["shopify_json", "shopify_js", "json_ld"],
    },
    {
        "url": "https://soundcraft.example.com/products/anc-wireless-earbuds-v2",
        "productName": "Active Noise Cancelling Wireless Earbuds V2",
        "brand": "SoundCraft Audio",
        "competitorPrice": 129.0,
        "compareAtPrice": 159.0,
        "currency": "USD",
        "ourBaselinePrice": 149.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "Free 2-day shipping on all orders",
        "sku": "SC-ANC-V2-WHT",
        "variantCount": 3,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://purematcha.example.com/products/ceremonial-matcha-tin-60g",
        "productName": "Organic Ceremonial Grade Matcha Tin 60g",
        "brand": "PureMatcha Co.",
        "competitorPrice": 46.0,
        "compareAtPrice": None,
        "currency": "USD",
        "ourBaselinePrice": 39.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "Free shipping on orders over $60",
        "sku": "PM-CER-60G",
        "variantCount": 2,
        "extractionSources": ["json_ld"],
    },
    {
        "url": "https://linenhome.example.com/products/french-flax-duvet-cover-queen",
        "productName": "French Flax Linen Duvet Cover Set (Queen)",
        "brand": "LinenHome Collective",
        "competitorPrice": 245.0,
        "compareAtPrice": 280.0,
        "currency": "USD",
        "ourBaselinePrice": 260.0,
        "stockStatus": "IN_STOCK",
        "freeShippingCondition": "Complimentary standard shipping on orders over $150",
        "sku": "LH-FLX-QN-OAT",
        "variantCount": 10,
        "extractionSources": ["shopify_json", "json_ld"],
    },
    {
        "url": "https://trailforge.example.com/products/merino-wool-base-layer-top",
        "productName": "200g Merino Wool Half-Zip Base Layer",
        "brand": "TrailForge Outdoors",
        "competitorPrice": 115.0,
        "compareAtPrice": 130.0,
        "currency": "USD",
        "ourBaselinePrice": 110.0,
        "stockStatus": "OUT_OF_STOCK",
        "freeShippingCondition": "Free shipping on orders over $100",
        "sku": "TF-MRN-HZ-M",
        "variantCount": 8,
        "extractionSources": ["shopify_json", "shopify_js", "json_ld"],
    },
]


def _build_csv_rows(raw_items: list[dict[str, Any]], locale: str) -> list[dict[str, Any]]:
    checked_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    rows: list[dict[str, Any]] = []
    for item in raw_items:
        comparison = calculate_price_comparison(
            item["competitorPrice"], item["ourBaselinePrice"]
        )
        snapshot = {**item, **comparison}
        analysis = build_fallback_merchandising_analysis(snapshot, locale=locale)
        record = {
            **snapshot,
            **analysis,
            "extractionSources": ",".join(item.get("extractionSources", [])),
            "aiAnalysisMode": "SampleShowcase",
            "checkedAt": checked_at,
        }
        rows.append({col: record.get(col, "") if record.get(col) is not None else "" for col in CSV_COLUMNS})
    return rows


def generate_sample_csvs(output_dir: Path = PROJECT_ROOT) -> tuple[Path, Path]:
    """Write sample_jp.csv and sample_en.csv in UTF-8 with BOM (utf-8-sig)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    jp_path = output_dir / "sample_jp.csv"
    en_path = output_dir / "sample_en.csv"

    for path, items, locale in (
        (jp_path, JP_RAW_SAMPLES, "ja"),
        (en_path, EN_RAW_SAMPLES, "en"),
    ):
        rows = _build_csv_rows(items, locale=locale)
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)

    return jp_path, en_path


if __name__ == "__main__":
    jp_file, en_file = generate_sample_csvs()
    print(f"Generated: {jp_file}")
    print(f"Generated: {en_file}")
