# Retail AI Assistant Architecture Document

## Overview
Single CLI agent simulating Personal Shopper (revenue-focused recommendations) and Customer Support (policy-based returns). Uses **tool calling** (function calls to data retrieval), rule-based reasoning to prevent hallucination. Data from CSVs/policy.txt loaded in-memory for speed.

## Structure
1. **RetailDataLoader**: Parses product_inventory.csv (tags list, stock dict, bools), orders.csv (dates), policy.txt (dict).
2. **Tools** (functions, called dynamically):
   - `search_products(filters)`: Multi-constraint filter (tags, price, vendor, sale), size/stock check, sort sale priority then bestseller_score desc.
   - `get_product(id)`: Returns product dict or None (refuse invalid).
   - `get_order(id)`: Returns order dict or None (refuse invalid).
   - `evaluate_return(id)`: Chains get_order/get_product, applies rules (window, sale/clearance/vendor/exchange/stock).
3. **RetailAgent**:
   - `classify_intent(query)`: Regex/keyword → role ('shopper'/'support'), action (tool name), params (parsed id/size/tags/sale/price).
   - `respond(...)`: Calls tool, generates templated explanation from results. Separate reasoning (explain filters/policy) from data.
4. **CLI Loop**: Interactive input → classify → tool call → respond.

## Tool Selection (Dynamic)
- Keywords 'return/refund/exchange' + order_id → support/evaluate_return.
- 'product/details' + pid → support/get_product.
- 'order' + oid → support/get_order.
- Else → shopper/search_products, parse tags ('modest','evening'), price ('under $300'), size ('size 8'), sale_pref.
Extensible.

## Anti-Hallucination Measures
- **Data-Driven**: All info from loaded dicts/CSVs, no generation.
- **Tool Separation**: Agent doesn't access data directly; tools fetch/filter.
- **Templates**: Responses format tool outputs + fixed reasoning (e.g. "Filtered by modest+size8 stock>0, prioritized sales").
- **Refusals**: Explicit None checks: "Order not found.", "No products match.", "Product not found.".
- **Rules**: Policy hardcoded as dict, deterministic application (days_since, vendor lookup).

## Why This Structure
- **Simplicity**: Stdlib Python, no deps/LLM (simulates agentic w/o API).
- **Eval Fit**: Multi-constraint (size/stock/sale/tags), business (sale prio, bestseller), reasoning in respond.
- **Scalable**: Easy tool add, intent patterns.
- **CLI Focus**: Per spec, interactive demo-friendly.

## Example Executions (CLI Trace)
1. Shopping: "modest evening under $300 size 8 sale" → classify shopper/search({'tags':['modest','evening'], 'max_price':300, 'size':'8', 'prefer_sale':True}) → filter stock['8']>0 + is_sale prio → "Filtered 15 modest evening gowns; prioritized 3 sales w/ size8 stock; top: Pxxxx (score 98, $226, stock8=5)..."
2. Support: "return O0001" → support/evaluate_return → get_order(P0015) + policy → "Order found, Lumiere normal, within 14d → full refund."
3. Edge: "return O1043" → "Order O1043 not found."

Total ~300 LOC, testable/robust.
