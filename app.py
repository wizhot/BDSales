# -*- coding: utf-8 -*-
from flask import Flask, render_template, request, jsonify, send_file, flash, redirect, url_for
import db, os, io, shutil
from datetime import datetime
import pandas as pd

app = Flask(__name__)
app.secret_key = 'gw-web-secret'

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sales.fdb')

@app.route('/')
def index():
    return render_template('index.html', stats=db.get_dashboard_stats(), recent=db.get_recent_orders(10))

@app.route('/products')
def products():
    rows, total = db.get_products()
    categories = db.get_product_categories()
    return render_template('products.html', rows=rows, categories=categories)

@app.route('/partners')
def partners():
    keyword = request.args.get('q', '')
    customers, total = db.get_customers(keyword=keyword)
    units = db.get_units()
    return render_template('partners.html', keyword=keyword, customers=customers, units=units)

@app.route('/customers')
def customers():
    keyword = request.args.get('q', '')
    rows, total = db.get_customers(keyword=keyword)
    return render_template('customers.html', keyword=keyword, rows=rows)

@app.route('/warehouses')
def warehouses():
    return render_template('warehouses.html')

@app.route('/units')
def units():
    keyword = request.args.get('q', '')
    rows = db.get_units()
    return render_template('units.html', keyword=keyword, rows=rows)

@app.route('/sales/create')
def sales_create():
    return render_template('sales_create.html', order_no=db.generate_order_no(),
                           products=db.get_products_for_sale(), warehouses=db.get_warehouses())

@app.route('/company')
def company():
    return render_template('company.html', info=db.get_company_info())

@app.route('/system/backup')
def system_backup():
    return render_template('system_backup.html')

@app.route('/system/restore')
def system_restore():
    return render_template('system_restore.html')

@app.route('/system/init')
def system_init():
    return render_template('system_init.html')

@app.route('/reports/history')
def reports_history():
    return render_template('reports/history.html', customers=db.get_customers_for_sale())

@app.route('/reports/ranking')
def reports_ranking():
    return render_template('reports/ranking.html', customers=db.get_customers_for_sale())

@app.route('/queries/advanced')
def queries_advanced():
    return render_template('queries/advanced.html', products=db.get_product_names())

@app.route('/queries/detail')
def queries_detail():
    return render_template('queries/detail.html')

@app.route('/queries/delivery')
def queries_delivery():
    return render_template('queries/delivery.html')

@app.route('/queries/summary')
def queries_summary():
    return render_template('queries/summary.html')

@app.route('/print/templates')
def print_templates():
    return render_template('print/templates.html', templates=db.get_print_templates())

@app.route('/customer_prices')
def customer_prices():
    return render_template('customer_prices.html')

@app.route('/api/products', methods=['GET', 'POST'])
def api_products():
    if request.method == 'GET':
        keyword = request.args.get('q', '')
        category = request.args.get('category', '')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 100))
        rows, total = db.get_products(keyword, category, page, per_page)
        return jsonify({'rows': rows, 'total': total, 'page': page, 'per_page': per_page})
    else:
        ok, msg = db.save_product(request.json)
        return jsonify({'success': ok, 'msg': msg})

@app.route('/api/products/<pid>', methods=['DELETE'])
def api_delete_product(pid):
    db.delete_product(pid)
    return jsonify({'success': True})

@app.route('/api/customers', methods=['GET'])
def api_search_customers():
    q = request.args.get('q', '')
    return jsonify(db.search_customers(q))

@app.route('/api/sales/customers', methods=['GET'])
def api_sales_customers():
    q = request.args.get('q', '')
    if q:
        return jsonify(db.search_customers(q))
    return jsonify(db.get_customers_for_sale())

@app.route('/api/customers', methods=['POST'])
def api_add_customer():
    ok, msg = db.save_customer(request.json)
    return jsonify({'success': ok, 'msg': msg})

@app.route('/api/customers/<pid>', methods=['PUT'])
def api_update_customer(pid):
    ok, msg = db.save_customer(request.json, pid)
    return jsonify({'success': ok, 'msg': msg})

@app.route('/api/customers/<pid>', methods=['DELETE'])
def api_delete_customer(pid):
    db.delete_customer(pid)
    return jsonify({'success': True})

@app.route('/api/units', methods=['POST'])
def api_add_unit():
    name = request.json.get('name', '')
    ok, msg = db.save_unit(name)
    return jsonify({'success': ok, 'msg': msg})

@app.route('/api/units/<uid>', methods=['PUT'])
def api_update_unit(uid):
    name = request.json.get('name', '')
    ok, msg = db.save_unit(name, uid)
    return jsonify({'success': ok, 'msg': msg})

@app.route('/api/units/<uid>', methods=['DELETE'])
def api_delete_unit(uid):
    db.delete_unit(uid)
    return jsonify({'success': True})

@app.route('/api/warehouses', methods=['GET'])
def api_get_warehouses():
    return jsonify(db.get_warehouses())

@app.route('/api/warehouses', methods=['POST'])
def api_add_warehouse():
    ok, msg = db.save_warehouse(request.json)
    return jsonify({'success': ok, 'msg': msg})

@app.route('/api/warehouses/<wid>', methods=['PUT'])
def api_update_warehouse(wid):
    ok, msg = db.save_warehouse(request.json, wid)
    return jsonify({'success': ok, 'msg': msg})

@app.route('/api/warehouses/<wid>', methods=['DELETE'])
def api_delete_warehouse(wid):
    db.delete_warehouse(wid)
    return jsonify({'success': True})

@app.route('/api/sales/create', methods=['POST'])
def api_create_sales():
    data = request.json
    header = data.get('header', {})
    items = data.get('items', [])
    result = db.create_sales_order(data)
    if result.get('success'):
        db.backfill_customer_prices(header.get('customer', ''), items)
    return jsonify(result)

@app.route('/api/orders/list', methods=['POST'])
def api_orders_list():
    data = request.json or {}
    rows, total, page, per_page = db.get_sales_orders(
        page=data.get('page', 1),
        per_page=data.get('per_page', 20),
        date_start=data.get('date_start', ''),
        date_end=data.get('date_end', ''),
        customer=data.get('customer', ''),
        order_no=data.get('order_no', '')
    )
    return jsonify({'rows': rows, 'total': total, 'page': page, 'per_page': per_page})

@app.route('/api/orders/<order_no>', methods=['GET'])
def api_order_detail(order_no):
    result = db.get_order_detail(order_no)
    if result:
        return jsonify(result)
    return jsonify({'error': '订单不存�?}), 404

@app.route('/api/orders/<order_no>/save_all', methods=['POST'])
def api_order_save_all(order_no):
    data = request.json
    header = data.get('header', {})
    items = data.get('items', [])
    try:
        ok = db.update_sales_order(order_no, data)
        if ok:
            db.backfill_customer_prices(header.get('customer', ''), items)
        return jsonify({'success': ok})
    except Exception as e:
        return jsonify({'success': False, 'msg': str(e)})

@app.route('/api/orders/<order_no>', methods=['DELETE'])
def api_delete_order(order_no):
    db.delete_sales_order(order_no)
    return jsonify({'success': True})

@app.route('/api/queries/advanced', methods=['POST'])
def api_query_advanced():
    data = request.json or {}
    conn = db.get_conn()
    cur = conn.cursor()
    try:
        where = []
        params = []
        if data.get('order_no'):
            where.append("so.order_no CONTAINING ?")
            params.append(data['order_no'])
        if data.get('date_start'):
            where.append("so.order_date >= ?")
            params.append(data['date_start'])
        if data.get('date_end'):
            where.append("so.order_date <= ?")
            params.append(data['date_end'])
        if data.get('customer'):
            where.append("so.customer_name CONTAINING ?")
            params.append(data['customer'])
        if data.get('product_name'):
            where.append("si.product_name CONTAINING ?")
            params.append(data['product_name'])
        sql = """SELECT so.order_no, so.order_date, so.customer_name, si.product_name, si.unit,
                 si.qty, si.price, si.amount
                 FROM sales_orders so JOIN sales_items si ON so.order_no = si.order_no"""
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY so.order_date DESC, so.order_no DESC"
        cur.execute(sql, params)
        cols = [desc[0] for desc in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        return jsonify(rows)
    finally:
        cur.close()
        conn.close()

@app.route('/api/queries/detail', methods=['POST'])
def api_query_detail():
    data = request.json or {}
    customers = data.get('customers', [])
    date_start = data.get('date_start', '')
    date_end = data.get('date_end', '')
    conn = db.get_conn()
    cur = conn.cursor()
    try:
        where = []
        params = []
        if customers:
            placeholders = ','.join(['?'] * len(customers))
            where.append(f"so.customer_name IN ({placeholders})")
            params.extend(customers)
        if date_start:
            where.append("so.order_date >= ?")
            params.append(date_start)
        if date_end:
            where.append("so.order_date <= ?")
            params.append(date_end)
        sql = """SELECT so.order_no, so.order_date, so.customer_name, si.product_name, si.unit,
                 si.qty, si.price, si.amount
                 FROM sales_orders so JOIN sales_items si ON so.order_no = si.order_no"""
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY so.order_date, so.customer_name, si.product_name"
        cur.execute(sql, params)
        cols = [desc[0] for desc in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        return jsonify(rows)
    finally:
        cur.close()
        conn.close()

@app.route('/api/queries/delivery', methods=['POST'])
def api_query_delivery():
    data = request.json or {}
    customers = data.get('customers', [])
    date_start = data.get('date_start', '')
    date_end = data.get('date_end', '')
    conn = db.get_conn()
    cur = conn.cursor()
    try:
        where = []
        params = []
        if customers:
            placeholders = ','.join(['?'] * len(customers))
            where.append(f"so.customer_name IN ({placeholders})")
            params.extend(customers)
        if date_start:
            where.append("so.order_date >= ?")
            params.append(date_start)
        if date_end:
            where.append("so.order_date <= ?")
            params.append(date_end)
        sql = """SELECT so.order_no, so.order_date, so.customer_name, so.contact, so.phone,
                 so.address, so.warehouse, so.remark
                 FROM sales_orders so"""
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY so.order_date DESC, so.order_no DESC"
        cur.execute(sql, params)
        cols = [desc[0] for desc in cur.description]
        orders = [dict(zip(cols, row)) for row in cur.fetchall()]
        for order in orders:
            cur.execute("SELECT product_name, unit, qty, price, amount FROM sales_items WHERE order_no = ? ORDER BY line_no",
                      (order['order_no'],))
            cols = [desc[0] for desc in cur.description]
            order['items'] = [dict(zip(cols, row)) for row in cur.fetchall()]
        return jsonify(orders)
    finally:
        cur.close()
        conn.close()

@app.route('/api/queries/summary', methods=['POST'])
def api_query_summary():
    data = request.json or {}
    customers = data.get('customers', [])
    date_start = data.get('date_start', '')
    date_end = data.get('date_end', '')
    conn = db.get_conn()
    cur = conn.cursor()
    try:
        where = []
        params = []
        if customers:
            placeholders = ','.join(['?'] * len(customers))
            where.append(f"so.customer_name IN ({placeholders})")
            params.extend(customers)
        if date_start:
            where.append("so.order_date >= ?")
            params.append(date_start)
        if date_end:
            where.append("so.order_date <= ?")
            params.append(date_end)
        sql = """SELECT si.product_name, SUM(si.qty) as total_qty, SUM(si.amount) as total_amount
                 FROM sales_orders so JOIN sales_items si ON so.order_no = si.order_no"""
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " GROUP BY si.product_name ORDER BY total_amount DESC"
        cur.execute(sql, params)
        cols = [desc[0] for desc in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        return jsonify(rows)
    finally:
        cur.close()
        conn.close()

@app.route('/api/reports/ranking/product', methods=['POST'])
def api_rank_product():
    data = request.json or {}
    rows = db.rank_by_product(date_start=data.get('date_start', ''), date_end=data.get('date_end', ''))
    return jsonify(rows)

@app.route('/api/reports/ranking/customer', methods=['POST'])
def api_rank_customer():
    data = request.json or {}
    rows = db.rank_by_customer(date_start=data.get('date_start', ''), date_end=data.get('date_end', ''))
    return jsonify(rows)

@app.route('/api/reports/ranking/monthly', methods=['POST'])
def api_rank_monthly():
    data = request.json or {}
    rows = db.rank_by_monthly(year=data.get('year', ''))
    return jsonify(rows)

@app.route('/api/print/templates', methods=['GET'])
def api_get_print_templates():
    return jsonify(db.get_print_templates())

@app.route('/api/print/templates/<tid>', methods=['GET'])
def api_get_print_template(tid):
    tpl = db.get_print_template(tid)
    if tpl:
        return jsonify(tpl)
    return jsonify({'error': '模板不存�?}), 404

@app.route('/api/print/templates', methods=['POST'])
def api_save_print_template():
    ok = db.save_print_template(request.json)
    return jsonify({'success': ok})

@app.route('/api/print/templates/<tid>', methods=['DELETE'])
def api_delete_print_template(tid):
    db.delete_print_template(tid)
    return jsonify({'success': True})

@app.route('/api/print/templates/<tid>/default', methods=['POST'])
def api_set_default_template(tid):
    db.set_default_template(tid)
    return jsonify({'success': True})

@app.route('/api/company', methods=['POST'])
def api_save_company():
    ok = db.save_company_info(request.json)
    return jsonify({'success': ok})

@app.route('/api/system/dbinfo', methods=['GET'])
def api_system_dbinfo():
    info = db.get_db_info()
    return jsonify(info)

@app.route('/api/system/backup/sales', methods=['GET'])
def api_system_backup():
    if os.path.exists(DB_PATH):
        return send_file(DB_PATH, as_attachment=True,
                         download_name=f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.fdb")
    return jsonify({'error': '数据库文件不存在'}), 404

@app.route('/api/system/restore', methods=['POST'])
def api_system_restore():
    if 'file' not in request.files:
        return jsonify({'success': False, 'msg': '未上传文�?})
    f = request.files['file']
    if f.filename == '':
        return jsonify({'success': False, 'msg': '未选择文件'})
    temp_path = DB_PATH + '.tmp'
    f.save(temp_path)
    try:
        test_conn = db.fdb.connect(database=temp_path, user='SYSDBA', password='masterkey', charset='UTF8')
        test_conn.execute("SELECT count(*) FROM rdb\$relations")
        test_conn.close()
        if os.path.exists(DB_PATH):
            backup_path = DB_PATH + '.bak'
            shutil.copy2(DB_PATH, backup_path)
        shutil.move(temp_path, DB_PATH)
        return jsonify({'success': True, 'msg': '恢复成功'})
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return jsonify({'success': False, 'msg': f'恢复失败: {str(e)}'})

@app.route('/api/system/init', methods=['POST'])
def api_system_init():
    db.init_tables()
    return jsonify({'success': True, 'msg': '系统初始化完�?})

@app.route('/export', methods=['POST'])
def api_export():
    data = request.json or {}
    rows = data.get('data', [])
    filename = data.get('filename', 'export')
    if not rows:
        return jsonify({'error': '无数据可导出'}), 400
    df = pd.DataFrame(rows)
    output = io.BytesIO()
    df.to_excel(output, index=False, engine='openpyxl')
    output.seek(0)
    return send_file(output, as_attachment=True,
                     download_name=f"{filename}.xlsx",
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@app.route('/api/customer_prices', methods=['GET'])
def api_get_customer_prices():
    customer = request.args.get('customer', '')
    product_code = request.args.get('product_code', '')
    keyword = request.args.get('keyword', '')
    rows = db.get_customer_prices(
        customer=customer or None,
        product_code=product_code or None,
        keyword=keyword
    )
    return jsonify(rows)

@app.route('/api/customer_prices', methods=['POST'])
def api_save_customer_price():
    ok, msg = db.save_customer_price(request.json)
    return jsonify({'success': ok, 'msg': msg})

@app.route('/api/customer_prices/batch', methods=['POST'])
def api_save_customer_prices_batch():
    items = request.json.get('items', [])
    ok, msg = db.save_customer_prices_batch(items)
    return jsonify({'success': ok, 'msg': msg})

@app.route('/api/customer_prices/<pid>', methods=['DELETE'])
def api_delete_customer_price(pid):
    db.delete_customer_price(pid)
    return jsonify({'success': True})

@app.route('/api/customer_prices/price', methods=['GET'])
def api_get_customer_price():
    customer = request.args.get('customer', '')
    product_code = request.args.get('product_code', '')
    price = db.get_customer_price(customer, product_code)
    return jsonify({'price': price})

@app.route('/api/customer_prices/customers', methods=['GET'])
def api_get_customer_price_customers():
    rows = db.get_customer_price_customers()
    return jsonify(rows)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
