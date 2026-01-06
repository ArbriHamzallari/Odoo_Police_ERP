# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import timedelta
from dateutil.relativedelta import relativedelta


class PoliceAsset(models.Model):
    _name = 'police.asset'
    _description = 'Police Asset'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Asset Name', required=True)
    asset_type = fields.Selection([
        ('vehicle', 'Vehicle'),
        ('weapon', 'Weapon'),
        ('equipment', 'Equipment'),
        ('device', 'Device'),
        ('other', 'Other'),
    ], string='Asset Type', default='other', required=True)
    serial_no = fields.Char(string='Serial Number', index=True)
    purchase_date = fields.Date(string='Purchase Date')
    state = fields.Selection([
        ('available', 'Available'),
        ('assigned', 'Assigned'),
        ('maintenance', 'In Maintenance'),
        ('retired', 'Retired'),
    ], string='State', default='available', tracking=True)
    
    # Category restrictions
    asset_category_id = fields.Many2one('police.category', string='Allowed Category', help='Restrict to specific police category (leave empty for all)')
    allowed_police_category_ids = fields.Many2many('police.category', 'police_asset_category_rel', 'asset_id', 'category_id', string='Allowed Categories', help='Leave empty to allow all categories')
    
    assigned_to_id = fields.Many2one('hr.employee', string='Assigned To', domain=[('is_officer', '=', True)], ondelete='set null')
    current_assignment_id = fields.Many2one('police.asset.assignment', string='Current Assignment', compute='_compute_current_assignment', store=False)
    
    next_service_date = fields.Date(string='Next Service Date', compute='_compute_next_service_date', store=True)
    maintenance_plan_monthly = fields.Boolean(string='Monthly Maintenance', default=False)
    usage_counter = fields.Integer(string='Usage Counter', default=0)
    
    assignment_ids = fields.One2many('police.asset.assignment', 'asset_id', string='Assignments')
    service_log_ids = fields.One2many('police.asset.service', 'asset_id', string='Service Logs')

    _sql_constraints = [
        ('serial_no_uniq', 'unique(serial_no)', 'Serial number must be unique!'),
    ]
    
    @api.depends('assignment_ids', 'state')
    def _compute_current_assignment(self):
        for record in self:
            current = record.assignment_ids.filtered(lambda a: 
                a.date_from <= fields.Date.today() and 
                (not a.date_to or a.date_to >= fields.Date.today())
            )
            record.current_assignment_id = current[0] if current else False
            if current:
                record.assigned_to_id = current[0].officer_id
    
    @api.depends('service_log_ids', 'maintenance_plan_monthly', 'purchase_date')
    def _compute_next_service_date(self):
        for record in self:
            if record.maintenance_plan_monthly:
                # Find last service date
                last_service = record.service_log_ids.sorted('service_date', reverse=True)[:1]
                if last_service and last_service.service_date:
                    record.next_service_date = last_service.service_date + relativedelta(months=1)
                elif record.purchase_date:
                    record.next_service_date = record.purchase_date + relativedelta(months=1)
                else:
                    record.next_service_date = False
            else:
                # Check maintenance plan
                plan = self.env['police.maintenance.plan'].search([
                    ('asset_type', '=', record.asset_type)
                ], limit=1)
                if plan and plan.interval_days > 0:
                    last_service = record.service_log_ids.sorted('service_date', reverse=True)[:1]
                    if last_service and last_service.service_date:
                        record.next_service_date = last_service.service_date + timedelta(days=plan.interval_days)
                    else:
                        record.next_service_date = False
                else:
                    record.next_service_date = False
    
    @api.constrains('assigned_to_id', 'asset_category_id', 'allowed_police_category_ids')
    def _check_category_restriction(self):
        for record in self:
            if record.assigned_to_id and record.assigned_to_id.police_category_id:
                # Check single category restriction
                if record.asset_category_id and record.assigned_to_id.police_category_id != record.asset_category_id:
                    raise ValidationError(_('This asset is restricted to %s category only!') % record.asset_category_id.name)
                
                # Check multiple categories restriction
                if record.allowed_police_category_ids and record.assigned_to_id.police_category_id not in record.allowed_police_category_ids:
                    raise ValidationError(_('This asset cannot be assigned to %s category!') % record.assigned_to_id.police_category_id.name)
    
    @api.model
    def _cron_daily_maintenance_reminders(self):
        """Daily maintenance reminders for assets"""
        days_ahead = int(self.env['ir.config_parameter'].sudo().get_param('police.asset.maintenance_reminder_days', '7'))
        target_date = fields.Date.today() + timedelta(days=days_ahead)
        
        assets_due = self.search([
            ('next_service_date', '<=', target_date),
            ('next_service_date', '>=', fields.Date.today()),
            ('state', 'in', ['available', 'assigned']),
        ])
        
        assets_overdue = self.search([
            ('next_service_date', '<', fields.Date.today()),
            ('state', 'in', ['available', 'assigned']),
        ])
        
        # Create activities for due assets
        for asset in assets_due:
            # Check if activity already exists
            existing = self.env['mail.activity'].search([
                ('res_id', '=', asset.id),
                ('res_model', '=', 'police.asset'),
                ('summary', '=', 'Maintenance Due'),
            ], limit=1)
            
            if not existing:
                asset.activity_schedule(
                    'mail.mail_activity_data_todo',
                    summary='Maintenance Due',
                    note=f'Asset {asset.name} maintenance due on {asset.next_service_date}.'
                )
        
        # Escalate overdue assets
        for asset in assets_overdue:
            asset.activity_schedule(
                'mail.mail_activity_data_todo',
                summary='Maintenance Overdue',
                note=f'Asset {asset.name} maintenance is OVERDUE since {asset.next_service_date}.'
            )
            asset.message_post(
                body=f'Maintenance overdue for asset {asset.name}.',
                subject='Maintenance Overdue'
            )


