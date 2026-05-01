# Retail AI Assistant 🚀 (Tool-Calling Simulation)

Data-driven Python agent for e-commerce: **Personal Shopper** (recs/search/similar) + **Customer Support** (orders/returns policy). Simulates LLM tool-calling w/ regex intents → functions (search/eval/order/product chains) → templates. Zero hallucination!

## 🎯 Features
- **Shopping**: Filter tags/price/size/stock, sale/bestseller sort (`recommend modest size 8 under $200`).
- **Upsell**: Similar to past order (`Recommend like order O0001` → chain order→product tags/size → search).
- **Support**: Order details (`details order O0002`), returns (`return O0001` → policy: days/vendor/sale/clearance).
- **Edge**: Invalid IDs → refusal "not found".
- 100 products (tags/sizes/stock/sale), orders, policy rules.

## 🚀 Quick Start
1. **Setup** (Windows venv):
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Streamlit UI** (Recommended - live chat http://localhost:8501):
   ```
   streamlit run streamlit_app.py
   ```
3. **Flask Alt** (http://localhost:5000):
   ```
   python app.py
   ```
4. **CLI Test**:
   ```
   python retail_agent.py
   ```

## 📹 Demo Video Script
See [DEMO.md](DEMO.md) for code tour + 6 scenarios recording guide.

## 🏗️ Architecture
- **retail_agent.py**: DataLoader (CSVs/policy), classify_intent (regex), tools (search_products, get_order/product, evaluate_return), respond templates/chains.
- **streamlit_app.py**: Chat UI w/ history/sidebar.
- **app.py**: Flask legacy.
- **Data**: product_inventory.csv (P0001-0100), orders.csv (O0001+), policy.txt.

## Examples (Test in UI/CLI)
```
recommend cocktail evening on sale
Recommend something like my previous order O0001  # NEW upsell
can I return order O0001  # Policy: full refund (Lumiere normal <14d)
details on order O0002
return order O9999  # Edge: not found
```

## Scalable & Production-Ready
- Stdlib + deps, fast in-memory data.
- Extensible: Add intents/tools easily.
- Deterministic (no LLM).

**Streamlit running - open localhost:8501 & record!** 🎥
