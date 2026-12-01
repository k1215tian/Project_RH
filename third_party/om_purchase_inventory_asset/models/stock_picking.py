from odoo import fields, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    asset_ids = fields.One2many('account.asset.asset', 'stock_picking_id', string='Assets', readonly=True)
