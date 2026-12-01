from odoo import fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    is_po_asset = fields.Boolean(string='Asset Purchase Order', default=False)
    asset_ids = fields.One2many('account.asset.asset', 'purchase_order_id', string='Assets', readonly=True)


