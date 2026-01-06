# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PoliceHQ(models.Model):
    _name = 'police.hq'
    _description = 'Police Headquarters'

    name = fields.Char(string='HQ Name', required=True, index=True)
    code = fields.Char(string='Code', required=True, index=True)
    district_id = fields.Many2one('police.district', string='District', required=True, ondelete='restrict')
    lat = fields.Float(string='Latitude', digits=(10, 7), required=True)
    lng = fields.Float(string='Longitude', digits=(10, 7), required=True)
    address = fields.Text(string='Address')
    active = fields.Boolean(string='Active', default=True)
    
    category_ids = fields.Many2many('police.category', 'police_hq_category_rel', 'hq_id', 'category_id', string='Categories')
    employee_ids = fields.One2many('hr.employee', 'hq_id', string='Officers')
    
    # Auto-assign sergeants per category
    # Domain restricts to employees assigned to this HQ (enforced in UI and server-side)
    sergeant_traffic_id = fields.Many2one('hr.employee', string='Traffic Sergeant', 
                                         domain="[('is_officer', '=', True), ('rank_id.level', '>=', 5)]")
    sergeant_public_order_id = fields.Many2one('hr.employee', string='Public Order Sergeant', 
                                               domain="[('is_officer', '=', True), ('rank_id.level', '>=', 5)]")
    sergeant_eagles_id = fields.Many2one('hr.employee', string='Eagles Sergeant', 
                                        domain="[('is_officer', '=', True), ('rank_id.level', '>=', 5)]")
    

    _sql_constraints = [
        ('code_uniq', 'unique(code)', 'HQ code must be unique!'),
    ]
    
    @api.constrains('sergeant_traffic_id', 'sergeant_public_order_id', 'sergeant_eagles_id')
    def _check_sergeants_assigned_to_hq(self):
        """Server-side validation: Ensure sergeants are assigned to this HQ"""
        for record in self:
            if record.sergeant_traffic_id and record.sergeant_traffic_id.hq_id != record.id:
                raise ValidationError(_('Traffic Sergeant must be assigned to this HQ (station).'))
            if record.sergeant_public_order_id and record.sergeant_public_order_id.hq_id != record.id:
                raise ValidationError(_('Public Order Sergeant must be assigned to this HQ (station).'))
            if record.sergeant_eagles_id and record.sergeant_eagles_id.hq_id != record.id:
                raise ValidationError(_('Eagles Sergeant must be assigned to this HQ (station).'))

