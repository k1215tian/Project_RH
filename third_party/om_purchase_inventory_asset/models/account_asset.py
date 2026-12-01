from odoo import _, api, fields, models


class AccountAssetAsset(models.Model):
    _inherit = 'account.asset.asset'

    _asset_log_fields = {
        'name', 'code', 'value', 'category_id', 'date', 'state', 'serial_number',
        'model_number', 'asset_data_status', 'location_id', 'custodian_id', 'responsible_id',
        'partner_id', 'invoice_id', 'purchase_order_id', 'stock_picking_id', 'lot_id',
    }

    purchase_order_id = fields.Many2one('purchase.order', string='Purchase Order', readonly=True, copy=False)
    purchase_line_id = fields.Many2one('purchase.order.line', string='Purchase Order Line', readonly=True, copy=False, index=True)
    purchase_order_line_id = fields.Many2one(
        'purchase.order.line', related='purchase_line_id', string='Purchase Order Line',
        store=True, readonly=True, copy=False, index=True,
    )
    purchase_product_category_id = fields.Many2one(
        'product.category', related='purchase_line_id.product_id.categ_id',
        string='Purchase Product Category', store=True, readonly=True, index=True,
    )
    purchase_product_category_code = fields.Char(
        related='purchase_product_category_id.code',
        string='Purchase Product Category Code', store=True, readonly=True, index=True,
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
    responsible_id = fields.Many2one('hr.employee', string='Borrower', ondelete='set null', index=True)
    log_ids = fields.One2many('account.asset.log', 'asset_id', string='Asset Logs', readonly=True)

    def _format_asset_log_value(self, field_name, value):
        if not value:
            return _('Not set')
        field = self._fields[field_name]
        if field.type == 'many2one':
            return value.display_name or _('Not set')
        if field.type == 'selection':
            return dict(field._description_selection(self.env)).get(value, value)
        return str(value)

    def _create_asset_log(self, event_type, details, responsible_id=None):
        self.ensure_one()
        responsible_id = responsible_id if responsible_id is not None else self.responsible_id
        event_names = {
            'create': _('Asset created / purchased'),
            'write': _('Asset updated'),
            'sold': _('Asset sold'),
            'disposal': _('Asset disposed of'),
        }
        self.env['account.asset.log'].sudo().with_context(skip_asset_log=True).create({
            'name': event_names[event_type],
            'asset_id': self.id,
            'event_type': event_type,
            'responsible_id': responsible_id.id if responsible_id else False,
            'details': details,
            'user_id': self.env.uid,
        })

    @api.model_create_multi
    def create(self, vals_list):
        assets = super().create(vals_list)
        if not self.env.context.get('skip_asset_log'):
            for asset in assets:
                details = [_('Asset: %s', asset.display_name)]
                for field_name in sorted(self._asset_log_fields):
                    value = asset[field_name]
                    if value:
                        details.append('%s: %s' % (
                            self._fields[field_name].string,
                            asset._format_asset_log_value(field_name, value),
                        ))
                asset._create_asset_log('create', '\n'.join(details))
        return assets

    def write(self, vals):
        tracked_fields = self._asset_log_fields.intersection(vals)
        old_values = {
            asset.id: {
                field_name: asset._format_asset_log_value(field_name, asset[field_name])
                for field_name in tracked_fields
            }
            for asset in self
        } if tracked_fields and not self.env.context.get('skip_asset_log') else {}
        old_responsibles = {
            asset.id: asset.responsible_id
            for asset in self
        } if tracked_fields and not self.env.context.get('skip_asset_log') else {}

        result = super().write(vals)
        for asset in self:
            changes = []
            for field_name in tracked_fields:
                new_value = asset._format_asset_log_value(field_name, asset[field_name])
                old_value = old_values[asset.id][field_name]
                if old_value != new_value:
                    changes.append('%s: %s → %s' % (
                        self._fields[field_name].string,
                        old_value,
                        new_value,
                    ))
            if changes:
                    event_type = self.env.context.get('asset_log_event_type', 'write')
                    asset._create_asset_log(
                        event_type,
                        '\n'.join(changes),
                        responsible_id=asset.responsible_id or old_responsibles[asset.id],
                    )
        return result

    def dispose(self, disposal_date=None, sale_lines=None, note=None):
        sale_lines = sale_lines or self.env['account.move.line']
        event_type = 'sold' if sale_lines else 'disposal'
        return super(AccountAssetAsset, self.with_context(
            asset_log_event_type=event_type,
        )).dispose(disposal_date=disposal_date, sale_lines=sale_lines, note=note)

    def action_mark_details_complete(self):
        self.write({'asset_data_status': 'complete'})

    def action_mark_details_pending(self):
        self.write({'asset_data_status': 'pending'})
