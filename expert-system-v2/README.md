# MediSys — Expert System v2

## Quick Start

### Website (Recommended)
Double-click `index.html` → opens in your browser → full working system!

### Python Console
```
python expert_system.py
```

## How to Use the Website

1. Click **Diagnose** in the top navigation
2. Click any symptom chips to select them (they glow gold)
3. Drag the slider to set your confidence (0.1 = barely there, 1.0 = certain)
4. Click **▶ Run Inference Engine**
5. See results with certainty percentages + full audit trail
6. Click the stage filter buttons (Stage 1–5) to explore each inference step

## Test Scenarios

| Symptoms | Expected Result |
|---|---|
| fever + cough + sore_throat | upper respiratory infection |
| fever + body_aches + fatigue + cough | influenza |
| chest_pain + shortness_of_breath + sweating | cardiac event + EMERGENCY |
| fever + stiff_neck + headache + light_sensitivity | meningitis + EMERGENCY |
| nausea + vomiting + diarrhea + abdominal_pain | gastroenteritis |
| cough + wheezing + shortness_of_breath | asthma exacerbation |

## Project Structure

```
expert-system-v2/
├── index.html          ← Complete website (open this!)
├── expert_system.py    ← Python console version
└── README.md
```

⚠ Educational prototype only. Not medical advice.
