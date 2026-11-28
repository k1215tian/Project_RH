from odoo import fields, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    asset_ids = fields.One2many('account.asset.asset', 'stock_picking_id', string='Assets', readonly=True)

    def _action_done(self):
        result = super()._action_done()
        purchase_lines = self.move_ids.purchase_line_id.filtered(lambda line: line.order_id.is_po_asset)
        bill_lines = purchase_lines.mapped('invoice_lines').filtered(
            lambda line: line.move_id.state == 'posted' and line.move_id.move_type == 'in_invoice'
        )
        for bill_line in bill_lines:
            bill_line.asset_create()
        return result
