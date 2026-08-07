# MARKDOWN REPORT

## Profitability Analysis — UPSC CSE Workbook (Pothi.com, India)

> ⚠️ **All figures below are ESTIMATES.** Pothi.com changes print costs, distribution percentages, and royalty structures over time. **You must verify the actual numbers on the live Pothi.com print cost and royalty calculator before publishing.**

### Calculation Assumptions
- **Platform:** Pothi.com (India)
- **Currency:** INR
- **Page Count:** 200 (at the configured "sweet spot")
- **Trim Size:** 8x11 (preferred trim)
- **Interior:** black-white (preferred interior)
- **Selling Price:** ₹599 (matches default)
- **BW Base Cost:** ₹60
- **BW Per-Page Rate:** ₹0.85
- **Distribution Fee:** The config lists two values — Pothi Store (20%) and Distributor (35%). I model the **Pothi Store (20%)** case as the primary scenario, since it yields the higher royalty. The distributor (35%) case is flagged as a downside risk in warnings.

---

### Step-by-Step Calculation (Primary: Pothi Store 20%)

**1. Estimated Print Cost**
```
print_cost = base_cost + (pages × per_page_rate)
           = 60 + (200 × 0.85)
           = 60 + 170
           = ₹230
```

**2. Estimated Distribution Fee (20%)**
```
distribution_fee = 599 × 0.20 = ₹119.80
```

**3. Author Royalty (Profit per Copy)**
```
royalty = selling_price − print_cost − distribution_fee
        = 599 − 230 − 119.80
        = ₹249.20
```

**4. Margin %**
```
margin = (249.20 / 599) × 100 ≈ 41.6%
```

✅ Profit per copy (₹249.20) ≥ minimum (₹150)
✅ Margin (41.6%) ≥ 30%

---

### Downside Scenario — Distributor Channel (35%)
```
distribution_fee = 599 × 0.35 = ₹209.65
royalty = 599 − 230 − 209.65 = ₹159.35
margin = 159.35 / 599 ≈ 26.6%
```
Under the wider distributor channel, profit (₹159.35) still clears the ₹150 minimum, but **margin falls to ~26.6%, below the 30% gate**. This means sales through distributors materially erode profitability. Plan your channel mix accordingly.

---

### Sensitivity Analysis (based on primary 20% scenario)

**A) Price decreases 15% → ₹509.15**
```
distribution_fee = 509.15 × 0.20 = ₹101.83
royalty = 509.15 − 230 − 101.83 = ₹177.32
margin = 177.32 / 509.15 ≈ 34.8%
```
✅ Still viable (profit ≥ ₹150, margin ≥ 30%).

**B) Page count increases 20% → 240 pages (price held at ₹599)**
```
print_cost = 60 + (240 × 0.85) = 60 + 204 = ₹264
distribution_fee = 599 × 0.20 = ₹119.80
royalty = 599 − 264 − 119.80 = ₹215.20
margin = 215.20 / 599 ≈ 35.9%
```
✅ Still viable. Note: 240 pages remains within the 100–300 viable range.

---

### Price Realism for Audience
- Research: medium spending power, **medium price sensitivity**, age 21–32.
- Audience budget config: India students typical book budget appears to top out around ₹800; premium workbook willingness up to ~₹800.
- **₹599 sits comfortably within the willingness-to-pay band** and is reasonable for a 200-page premium UPSC workbook. Given medium price sensitivity, ₹599 is defensible but not bargain-priced — appropriate for a value-added product.

✅ Price is realistic for the target audience.

---

### Recommendation
**PROCEED.** At the default ₹599 price with a 200-page BW interior, the workbook clears all profit gates comfortably through the Pothi Store channel (~41.6% margin, ₹249 profit/copy). It remains viable even with a 15% price cut or a 20% page increase. **The key risk is the distributor channel (35% fee), which drops margin below 30%.** Favor the Pothi Store / direct channel, or consider a modest price uplift (e.g., ₹649) if you expect significant distributor-channel volume.

> ⚠️ **VERIFY BEFORE PUBLISHING:** Confirm exact print cost and royalty on the live Pothi.com calculator at pothi.com. These estimates may not reflect current Pothi.com rates.

---

# JSON DATA