import csv
import json
import ast
import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import os

class RetailDataLoader:
    def __init__(self, data_dir: str = '.'):
        self.products: Dict[str, Dict[str, Any]] = {}
        self.orders: Dict[str, Dict[str, Any]] = {}
        self.policy = self._load_policy()
        self.raw_policy = self._load_policy_raw()
        self._load_products(os.path.join(data_dir, 'product_inventory.csv'))
        self._load_orders(os.path.join(data_dir, 'orders.csv'))

    def _load_policy(self) -> Dict[str, Any]:
        policy_text = self._load_policy_raw()
        policy = {
            'normal': {'days': 14, 'refund': True},
            'sale': {'days': 7, 'refund': False, 'store_credit': True},
            'clearance': {'final_sale': True},
            'vendors': {
                'Aurelia Couture': {'exchanges_only': True},
                'Nocturne': {'days': 21}
            },
            'exchange': {'size_ok': True, 'customer_shipping': True}
        }
        return policy

    def _load_policy_raw(self) -> str:
        with open('policy.txt', 'r') as f:
            return f.read()

    def _load_products(self, path: str):
        with open(path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                row['tags'] = [t.strip() for t in row['tags'].split(',') if t.strip()]
                row['sizes_available'] = [s.strip() for s in row['sizes_available'].split('|') if s.strip()]
                row['stock_per_size'] = ast.literal_eval(row['stock_per_size'])
                row['is_sale'] = row['is_sale'].lower() == 'true'
                row['is_clearance'] = row['is_clearance'].lower() == 'true'
                self.products[row['product_id']] = row

    def _load_orders(self, path: str):
        with open(path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                row['order_date'] = datetime.fromisoformat(row['order_date'])
                self.orders[row['order_id']] = row

def search_products(filters: Dict[str, Any], loader: RetailDataLoader) -> List[Dict[str, Any]]:
    results = []
    for pid, prod in loader.products.items():
        match = True
        tags = [t.lower() for t in prod['tags']]
        if 'tags' in filters:
            if not all(any(tag in tags for tag in filter_tags) for filter_tags in filters['tags']):
                match = False
        if 'max_price' in filters and float(prod['price']) > filters['max_price']:
            match = False
        if 'min_price' in filters and float(prod['price']) < filters['min_price']:
            match = False
        if 'vendor' in filters and prod['vendor'] != filters['vendor']:
            match = False
        if 'size' in filters:
            if filters['size'] not in prod['sizes_available'] or prod['stock_per_size'].get(filters['size'], 0) == 0:
                match = False
        if match:
            results.append(prod)
    # Sort: sale first, then bestseller desc
    results.sort(key=lambda p: (-p['is_sale'], -int(p['bestseller_score'])))
    return results[:5]

def get_product(product_id: str, loader: RetailDataLoader) -> Optional[Dict[str, Any]]:
    prod = loader.products.get(product_id)
    return prod

def get_order(order_id: str, loader: RetailDataLoader) -> Optional[Dict[str, Any]]:
    return loader.orders.get(order_id)

def evaluate_return(order_id: str, loader: RetailDataLoader) -> str:
    order = get_order(order_id, loader)
    if not order:
        return f"Order {order_id} not found."
    prod = get_product(order['product_id'], loader)
    if not prod:
        return "Product not found."
    delivery_date = order['order_date'] + timedelta(days=7)
    today = datetime.now()
    days_since = (today - delivery_date).days
    is_sale = prod['is_sale']
    is_clearance = prod['is_clearance']
    vendor = prod['vendor']
    if is_clearance:
        return "Clearance item: Final sale. No returns or exchanges."
    vendor_days = loader.policy['vendors'].get(vendor, {}).get('days')
    base_days = 7 if is_sale else 14
    days_window = vendor_days or base_days
    if days_since > days_window:
        return f"Return window exceeded ({days_window} days for {'' if vendor_days is None else vendor + ' '})."
    if vendor == 'Aurelia Couture':
        return f"Aurelia Couture: Exchanges only (if stock available), no refunds."
    if is_sale:
        return "Sale item: Eligible for store credit only."
    stock_for_size = prod['stock_per_size'].get(order['size'], 0)
    exchange_ok = stock_for_size > 0 or loader.policy['exchange']['size_ok']
    return f"Eligible for full refund within window. Exchange for same size available: {exchange_ok}. Customer pays return shipping unless defective."

def list_orders(loader: RetailDataLoader) -> str:
    orders_list = list(loader.orders.values())
    total_orders = len(orders_list)
    total_revenue = sum(float(o['price_paid']) for o in orders_list)
    # Recent orders: sort by date desc, top 10
    recent_orders = sorted(orders_list, key=lambda o: o['order_date'], reverse=True)[:10]
    table_lines = '| ID | Date | Product | Size | Price | Customer |\\n|-------|----------|---------|------|--------|----------|'
    for o in recent_orders:
        date_str = o['order_date'].strftime('%Y-%m-%d')
        table_lines += f"\\n| {o['order_id']} | {date_str} | {o['product_id']} | {o['size']} | ${o['price_paid']} | {o['customer_id']} |"
    summary = f"**Total Orders: {total_orders} | Total Revenue: ${total_revenue:.0f}**\\n\\n**Recent Orders (top 10):**\\n{table_lines}"
    return summary

class RetailAgent:
    def __init__(self):
        self.loader = RetailDataLoader()
        self.roles = {
            'shopper': 'Personal Shopper (Revenue Agent)',
            'support': 'Customer Support Assistant (Operations Agent)'
        }

    def classify_intent(self, query: str) -> tuple[str, str, Dict]:
        query_lower = query.lower()
        if re.search(r'\ball\s*(orders|get all orders?)\b', query_lower):
            return 'support', 'list_orders', {}
        if re.search(r'return\s+policy|what.*policy|policy.*return', query_lower):
            return 'support', 'get_policy', {}
        if re.search(r'\b(return|refund|exchange)\b', query_lower):
            order_match = re.search(r'(O\d+)', query)
            return 'support', 'evaluate_return', {'order_id': order_match.group(1) if order_match else None}
        elif re.search(r'recommend.*order|like.*order\s+(O\d+)|similar.*order\s+(O\d+)', query_lower):
            order_match = re.search(r'(O\d+)', query)
            return 'shopper', 'recommend_similar_order', {'order_id': order_match.group(1) if order_match else None}
        elif re.search(r'\b(product|details?)\b', query_lower):
            prod_match = re.search(r'(P\d+)', query)
            return 'support', 'get_product', {'product_id': prod_match.group(1) if prod_match else None}
        elif re.search(r'\b(order)\b', query_lower):
            order_match = re.search(r'(O\d+)', query)
            return 'support', 'get_order', {'order_id': order_match.group(1) if order_match else None}
        else:  # Recommend
            filters = {}
            tags = []
            if 'modest' in query_lower: tags.append('modest')
            if 'evening' in query_lower or 'gown' in query_lower: tags.append('evening')
            if tags: filters['tags'] = tags
            size_match = re.search(r'size\s*(\d+)', query_lower)
            if size_match: filters['size'] = size_match.group(1)
            if 'sale' in query_lower or 'on sale' in query_lower: filters['prefer_sale'] = True
            price_match = re.search(r'under\s*\$?(\d+)', query_lower)
            if price_match: filters['max_price'] = float(price_match.group(1))
            return 'shopper', 'search_products', {'filters': filters}

    def respond(self, intent: str, action: str, params: Dict, query: str) -> str:
        role = self.roles['shopper' if intent == 'shopper' else 'support']
        if action == 'search_products':
            results = search_products(params['filters'], self.loader)
            if not results:
                return f"{role}: No products match your criteria. Try broader search (e.g., 'recommend cocktail dresses')."
            recs = '\\n'.join([f"{p['title']} (ID: {p['product_id']}, ${p['price']}, Vendor: {p['vendor']}, Tags: {', '.join(p['tags'][:3])})" for p in results])
            return f"{role}: Top recommendations:\\n{recs}\\nConsider sale items for value!"
        elif action == 'list_orders':
            return f"{role}: {list_orders(self.loader)}\\n\\nFor full list (100 orders), check orders.csv."
        elif action == 'get_product':
            prod = get_product(params['product_id'], self.loader)
            if not prod:
                return f"{role}: Product {params['product_id']} not found."
            stock = sum(prod['stock_per_size'].values())
            return f"{role}: {prod['title']}, Price: ${prod['price']}, Stock: {stock}, Tags: {', '.join(prod['tags'])}, Sizes: {', '.join(prod['sizes_available'])}"
        elif action == 'get_order':
            order = get_order(params['order_id'], self.loader)
            if not order:
                return f"{role}: Order {params['order_id']} not found."
            return f"{role}: Order {params['order_id']}: Product {order['product_id']}, Size {order['size']}, Paid ${order['price_paid']}, Date {order['order_date'].strftime('%Y-%m-%d')}"
        elif action == 'recommend_similar_order':
            order_id = params['order_id']
            order = get_order(order_id, self.loader)
            if not order:
                return f"{role}: Order {order_id} not found."
            prod = get_product(order['product_id'], self.loader)
            if not prod:
                return f"{role}: Product for order {order_id} not found."
            filters = {'tags': prod['tags'], 'size': order['size']}
            results = search_products(filters, self.loader)
            if not results:
                return f"{role}: No similar products to your {order['product_id']} (tags: {', '.join(prod['tags'])}, size {order['size']}) available."
            recs = '\\n'.join([f"{p['title']} (ID: {p['product_id']}, ${p['price']}, Vendor: {p['vendor']})" for p in results])
            return f"{role}: Similar to your order {order_id} ({prod['title']}, size {order['size']}, tags {', '.join(prod['tags'])}):\\n{recs}\\nConsider sales for value!"
        elif action == 'get_policy':
            return f"{role}:\\n\\n{self.loader.raw_policy}"
        elif action == 'evaluate_return':
            return f"{role}: {evaluate_return(params['order_id'], self.loader)}"
        return f"{role}: Understood. For recommendations like past order, say 'recommend like order O0001'. For shopping, 'recommend modest under $200'. For returns, 'return order O0001'."

    def run(self):
        print("Retail AI Assistant ready! Roles: Personal Shopper & Support. Type 'quit' to exit.")
        print("Examples: 'recommend cocktail', 'return order O0001', 'product P0001'")
        while True:
            query = input("\nYou: ").strip()
            if query.lower() in ['quit', 'exit']:
                break
            intent, action, params = self.classify_intent(query)
            response = self.respond(intent, action, params, query)
            print(f"Agent ({self.roles[intent.split('_')[0]]}): {response}")

if __name__ == '__main__':
    agent = RetailAgent()
    agent.run()
