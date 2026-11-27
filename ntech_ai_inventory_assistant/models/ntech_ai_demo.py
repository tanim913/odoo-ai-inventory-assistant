"""One-click demo data, so the assistant has real numbers to talk about.

Everything is created with the public ORM API, exactly like a developer would
do it from a wizard: products, on hand quantities, a reorder rule and a few
confirmed sale orders spread over the last month.
"""
import logging
from datetime import timedelta

from odoo import _, fields, models

_logger = logging.getLogger(__name__)

DEMO_PRODUCTS = [
    # default_code, name, cost, price, on hand, sold units per order
    ('NT-100', 'NTech Ceramic Mug', 3.20, 9.90, 240, 12),
    ('NT-200', 'NTech Bluetooth Speaker', 34.00, 79.00, 35, 4),
    ('NT-300', 'NTech Office Chair', 120.00, 249.00, 8, 2),
    ('NT-400', 'NTech USB-C Cable 2m', 1.80, 6.50, 900, 40),
]


class NtechAiDemo(models.TransientModel):
    _name = 'ntech.ai.demo'
    _description = 'NTech AI Assistant Demo Data Loader'

    def action_load_demo_data(self):
        """Create (or reuse) the masterclass dataset. Safe to run twice."""
        products = self._create_products()
        self._set_stock(products)
        self._create_reordering_rule(products)
        self._create_sales(products)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('NTech Masterclass'),
                'message': _('%s demo products are ready. Open one and use the AI Assistant tab.',
                             len(products)),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }

    def _create_products(self):
        Product = self.env['product.template']
        products = Product.browse()
        for code, name, cost, price, _on_hand, _sold in DEMO_PRODUCTS:
            product = Product.search([('default_code', '=', code)], limit=1)
            if not product:
                product = Product.create({
                    'name': name,
                    'default_code': code,
                    'type': 'consu',
                    'is_storable': True,
                    'standard_price': cost,
                    'list_price': price,
                })
            products |= product
        return products

    def _set_stock(self, products):
        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1)
        if not warehouse:
            return
        location = warehouse.lot_stock_id
        Quant = self.env['stock.quant'].with_context(inventory_mode=True)
        for code, _name, _cost, _price, on_hand, _sold in DEMO_PRODUCTS:
            product = products.filtered(lambda p: p.default_code == code).product_variant_id
            if not product:
                continue
            if product.qty_available:
                continue  # stock already set, do not stack it up on re-run
            quant = Quant.create({
                'product_id': product.id,
                'location_id': location.id,
                'inventory_quantity': on_hand,
            })
            quant.action_apply_inventory()

    def _create_reordering_rule(self, products):
        chair = products.filtered(lambda p: p.default_code == 'NT-300').product_variant_id
        if not chair:
            return
        Orderpoint = self.env['stock.warehouse.orderpoint']
        if Orderpoint.search_count([('product_id', '=', chair.id)]):
            return
        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.env.company.id)], limit=1)
        Orderpoint.create({
            'product_id': chair.id,
            'warehouse_id': warehouse.id,
            'location_id': warehouse.lot_stock_id.id,
            'product_min_qty': 10,
            'product_max_qty': 40,
        })

    def _create_sales(self, products):
        partner = self.env['res.partner'].search([('name', '=', 'NTech Demo Customer')], limit=1)
        if not partner:
            partner = self.env['res.partner'].create({
                'name': 'NTech Demo Customer',
                'email': 'demo@example.com',
            })
        SaleOrder = self.env['sale.order']
        if SaleOrder.search_count([('partner_id', '=', partner.id)]):
            return  # demo sales already generated
        today = fields.Datetime.now()
        # Three orders in the last month, so "sold last 30 days" is not empty.
        for index, days_ago in enumerate((3, 12, 25)):
            lines = []
            for code, _name, _cost, _price, _on_hand, sold in DEMO_PRODUCTS:
                variant = products.filtered(lambda p: p.default_code == code).product_variant_id
                if variant:
                    lines.append((0, 0, {
                        'product_id': variant.id,
                        'product_uom_qty': sold * (index + 1),
                    }))
            order = SaleOrder.create({'partner_id': partner.id, 'order_line': lines})
            try:
                order.action_confirm()
                order.write({'date_order': today - timedelta(days=days_ago)})
            except Exception as error:  # keep the install green whatever happens
                _logger.warning('NTech demo: could not confirm order %s (%s)', order.name, error)
