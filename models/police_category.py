# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class PoliceCategory(models.Model):
    _name = 'police.category'
    _description = 'Police Category'

    name = fields.Char(string='Category Name', required=True)
    code = fields.Char(string='Code', required=True)
    description = fields.Text(string='Description')
    active = fields.Boolean(string='Active', default=True)
    
    # Category types: traffic, public_order, eagles
    category_type = fields.Selection([
        ('traffic', 'Traffic Police (Policia Rrugore)'),
        ('public_order', 'Public Order Police (Policia e Rendit)'),
        ('eagles', 'Eagles Unit (Shqiponjat)'),
    ], string='Category Type', required=True)
    
    employee_ids = fields.One2many('hr.employee', 'police_category_id', string='Officers')
    hq_ids = fields.Many2many('police.hq', 'police_hq_category_rel', 'category_id', 'hq_id', string='HQs')

