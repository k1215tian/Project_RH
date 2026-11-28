from odoo import fields, models


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    is_po_asset = fields.Boolean(
        string='Asset Purchase', related='order_id.is_po_asset', store=True, readonly=True,
    )
    asset_ids = fields.One2many(
        'account.asset.asset', 'purchase_order_line_id', string='Assets', readonly=True,
    )
