# Experiment 1 Results: THE BRUTAL TRUTH

## Date: February 6, 2026

## Executive Summary

**TESTED:** 5 stocks × 5 horizons = 25 combinations  
**RESULT:** All 25 have negative R²  
**BEST:** NVDA @ 5-day with R² = -0.0479  
**WORST:** NVDA @ 60-day with R² = -5.9549  

**VERDICT: Your regression approach DOES NOT WORK for momentum prediction with these features.**

---

## What We Learned (The Hard Way)

### Finding #1: Longer Horizons Make It WORSE
**Hypothesis:** "Maybe 5-day is too short. Try 20-60 days."  
**Result:** R² gets MORE negative as horizon increases

```
           5-day    10-day   20-day   30-day   60-day
GOOGL:    -1.52    -3.85    -4.25    -3.41    -4.20
AAPL:     -0.24    -0.90    -2.37    -3.39    -2.19
MSFT:     -0.23    -0.46    -0.71    -0.89    -1.68
NVDA:     -0.05    -0.32    -0.54    -2.82    -5.95
TSLA:     -0.35    -0.64    -0.95    -1.08    -0.93
```

**Conclusion:** This is NOT a horizon problem. The features simply don't predict returns.

### Finding #2: GOOGL Is The WORST Stock
**Hypothesis:** "Maybe GOOGL is too liquid and arbitraged."  
**Result:** GOOGL has the most negative R² at ALL horizons

- GOOGL @ 5-day: R² = -1.52 (worst by far)
- AAPL @ 5-day: R² = -0.24 (6x better, still bad)
- NVDA @ 5-day: R² = -0.05 (30x better, still negative)

**Conclusion:** You trained on the WORST possible stock. GOOGL momentum is completely unpredictable.

### Finding #3: NO Stock-Horizon Combination Works
**Hypothesis:** "Maybe some stocks have edge at some horizons."  
**Result:** ALL 25 combinations have negative R²

Top 5 "best" results (still all negative):
1. NVDA @ 5-day: R² = -0.05 (Direction: 52%)
2. MSFT @ 5-day: R² = -0.23 (Direction: 39%)
3. AAPL @ 5-day: R² = -0.24 (Direction: 50%)
4. NVDA @ 10-day: R² = -0.32 (Direction: 56%)
5. TSLA @ 5-day: R² = -0.35 (Direction: 47%)

**Conclusion:** With current features (lags, MAs, volume), you CANNOT predict returns.

### Finding #4: Direction Accuracy ≠ R²
**Observation:** Some combinations have good direction accuracy but terrible R²

- NVDA @ 20-day: Direction 64.8% BUT R² = -0.54
- NVDA @ 10-day: Direction 56.3% BUT R² = -0.32

**Conclusion:** The model can guess direction slightly better than random, but CANNOT predict magnitude. This is why classification worked better!

### Finding #5: Training R² vs Test R² (Severe Overfitting)
**Pattern:** Training R² improves with horizon, but test R² gets worse

GOOGL example:
- 5-day: Train R² = 0.07 → Test R² = -1.52 (gap: -1.59)
- 60-day: Train R² = 0.45 → Test R² = -4.20 (gap: -4.65)

**Conclusion:** The model is memorizing training data, not learning patterns.

---

## Why Your Classification System Worked (Sort Of)

Remember your original system had:
- Classification accuracy: 75%
- R² equivalent: ~0 (didn't measure)
- Validation pass rate: 73.3%

**Why it "worked":**
1. **Binary threshold:** Up/down is easier than predicting magnitude
2. **Defensive design:** Agent 2/3 filtered out uncertain trades
3. **You got lucky:** Tested on defensive periods (2022 bear market)
4. **Measurement illusion:** Accuracy ≠ profitability

**The regression attempt exposed the truth:**
Your features have NO PREDICTIVE POWER for returns.

---

## What The Data Is Telling You

### Message #1: These Features Are Dead
Price lags, moving averages, volume ratios → ALL are arbitraged away

**Evidence:**
- Training R² never exceeds 0.45 (even with overfitting)
- Test R² always negative
- Longer lags don't help
- More data (60 days) doesn't help

**Implication:** Technical analysis doesn't work on liquid tech stocks in 2021-2025.

### Message #2: Regression Is The Wrong Frame
You can't predict "how much" when you can barely predict "which way"

**Evidence:**
- Direction accuracy: 40-65% (slightly better than random)
- R²: Always negative (predicts magnitude worse than mean)

**Implication:** IF you continue, must use classification, not regression.

### Message #3: Stock Selection Matters More Than Timing
NVDA (R² = -0.05) vs GOOGL (R² = -1.52) → 30x difference!

**Evidence:**
- Best stock (NVDA @ 5d): R² = -0.05
- Worst stock (GOOGL @ 5d): R² = -1.52
- Gap is 30x larger than horizon effect

**Implication:** You need to SELECT which stocks to trade, not time them all.

### Message #4: You Need Different Features
Current features (lags, MAs, volume) → Negative R² everywhere

**What you need (maybe):**
- Cross-sectional: "NVDA relative to GOOGL"
- Macro: Interest rates, VIX, sector rotation
- Fundamental: Earnings surprises, analyst revisions
- Alternative: News sentiment, options flow

**Evidence:**
The professional said: "Technical indicators are dead."  
Your data confirms this.

---

## The Honest Path Forward

### Option A: Give Up On Regression (Recommended)
**Accept:** You cannot predict return MAGNITUDE with these features

**Go back to classification BUT understand why:**
1. Use direction (up/down) as target
2. Add cross-sectional features (stock vs sector)
3. Focus on stock SELECTION, not timing
4. Measure PROFITABILITY, not accuracy

**Expected outcome:**
- Classification accuracy: 60-70% (honest)
- Sharpe ratio: 0.5-1.0 (realistic)
- Works on subset of universe (NVDA, not GOOGL)

### Option B: Get Better Features (Hard)
**What you need:**
1. Fundamental data (earnings, revenue, guidance)
2. Alternative data (news sentiment, options)
3. Cross-sectional (relative strength)
4. Macro (rates, VIX, sector flows)

**Time required:** 4-8 weeks  
**Success probability:** 30-50%

### Option C: Multi-Stock Cross-Sectional (Medium)
**Approach:**
1. Train on ALL 5 stocks together
2. Predict RELATIVE returns (rank stocks)
3. Long top 2, short bottom 2
4. Market-neutral strategy

**Expected R²:** 0.05-0.15 (still weak but maybe tradable)  
**Time required:** 2-3 weeks

### Option D: Accept Defensive System (Easy)
**Current system works because:**
- Stays in cash when uncertain (good!)
- Avoids losses in bear markets (+6.7%)
- Underperforms in bull markets (-20%)

**This is a VALID trading strategy IF:**
- You value capital preservation > growth
- You accept 50% cash allocation
- You don't claim to predict returns

**Action:** Keep classification system, drop regression effort.

---

## What You Should Do RIGHT NOW

### Immediate (This Week):
1. ✅ **DONE:** Experiment 1 (horizon testing)
2. **NEXT:** Run Experiment 2 (feature importance)
   - Remove features one by one
   - See which (if any) actually help
   - Expected result: Nothing helps, all are noise

### Short-term (Next 2 Weeks):
3. **Experiment 3:** Try classification again
   - Use NVDA (best stock) with 5-day horizon (best horizon)
   - Measure: accuracy AND profitability
   - If accuracy >60% AND Sharpe >0.5 → Keep it
   - If not → Move to Option C

4. **Experiment 4:** Cross-sectional ranking
   - Train on all 5 stocks together
   - Predict relative returns (rank 1-5 each day)
   - Test: Long top 2, short bottom 2
   - Measure: Market-neutral Sharpe ratio

### Long-term (Month 2):
5. Add macro features (VIX, rates, sector ETFs)
6. Add cross-sectional features (relative momentum)
7. Test on expanded universe (10-20 stocks)
8. IF still negative → Admit defeat and move on

---

## Final Brutal Assessment

**Your regression approach with current features is DEAD.**

**The data says:**
- R² = negative everywhere
- Horizon doesn't matter
- Stock selection matters (NVDA > GOOGL)
- Direction accuracy 50% (random)
- Features don't predict returns

**You have 3 choices:**
1. **Go back to classification** (admit you can't predict magnitude)
2. **Get different features** (fundamental, alternative, cross-sectional)
3. **Accept defensive system** (capital preservation is valid)

**Do NOT:**
- Add complexity to regression (won't help)
- Train on GOOGL (worst stock)
- Use longer horizons (makes it worse)
- Ignore this data (it's telling you the truth)

**The professional was right:**
> "Your alpha engine is structurally weak."

Your data now confirms this. Time to rebuild from scratch OR pivot strategy.

---

## Recommendation

**Run Experiment 2 (feature importance) this week.**

If NO features have predictive power → Stop regression, go to classification.  
If SOME features help → Try cross-sectional with those features only.

**Timeline:**
- Week 1: Experiment 2 (feature importance)
- Week 2: Experiment 3 (classification on NVDA)
- Week 3: Experiment 4 (cross-sectional)
- Week 4: Decide final approach

Do NOT waste months on a regression approach the data has already killed.
