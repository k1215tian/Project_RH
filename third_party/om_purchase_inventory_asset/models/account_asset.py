from odoo import fields, models


class AccountAssetAsset(models.Model):
    _inherit = 'account.asset.asset'

    purchase_order_id = fields.Many2one('purchase.order', string='Purchase Order', readonly=True, copy=False)
    purchase_line_id = fields.Many2one('purchase.order.line', string='Purchase Order Line', readonly=True, copy=False, index=True)
    purchase_order_line_id = fields.Many2one(
        'purchase.order.line', related='purchase_line_id', string='Purchase Order Line',
        store=True, readonly=True, copy=False, index=True,
    )
    stock_picking_id = fields.Many2one('stock.picking', string='Receipt', readonly=True, copy=False)
    stock_move_line_id = fields.Many2one('stock.move.line', string='Receipt Line', readonly=True, copy=False, index=True)
    lot_id = fields.Many2one('stock.lot', string='Lot/Serial Number', readonly=True, copy=False)
    serial_number = fields.Char(string='Serial Number', index=True)
    model_number = fields.Char(string='Model Number')
    asset_data_status = fields.Selection(
        [('pending', 'Details Pending'), ('complete', 'Details Complete')],
        string='Asset Data Status', default='pending', required=True, copy=False,
    )
    location_id = fields.Many2one('stock.location', string='Current Location')
    custodian_id = fields.Many2one('res.users', string='Custodian')

    def action_mark_details_complete(self):
        self.write({'asset_data_status': 'complete'})

    def action_mark_details_pending(self):
        self.write({'asset_data_status': 'pending'})
