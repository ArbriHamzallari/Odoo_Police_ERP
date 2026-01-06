# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class PoliceForensicsRequest(models.Model):
    _name = 'police.forensics.request'
    _description = 'Forensics Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Request Number', required=True, copy=False, readonly=True, index=True, default='New')
    case_id = fields.Many2one('police.case', string='Case', required=True, ondelete='cascade')
    incident_id = fields.Many2one('police.incident.report', string='Incident', related='case_id.incident_id', store=True, readonly=True)
    location_id = fields.Many2one('police.location', string='Location', related='case_id.location_id', store=True, readonly=True)
    category_id = fields.Many2one('police.incident.category', string='Category', related='case_id.category_id', store=True, readonly=True)
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ], string='Priority', related='case_id.priority', store=True, readonly=True)
    assigned_staff_id = fields.Many2one('hr.employee', string='Assigned Staff', domain=[('is_officer', '=', False)], ondelete='set null')
    
    requested_at = fields.Datetime(string='Requested At', default=fields.Datetime.now, required=True)
    request_type = fields.Selection([
        ('crime_scene', 'Crime Scene Analysis'),
        ('fingerprint', 'Fingerprint Analysis'),
        ('dna', 'DNA Analysis'),
        ('ballistics', 'Ballistics Analysis'),
        ('digital', 'Digital Forensics'),
        ('other', 'Other'),
    ], string='Request Type', default='crime_scene')
    
    state = fields.Selection([
        ('requested', 'Requested'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='State', default='requested', tracking=True)
    
    notes = fields.Text(string='Notes')
    
    @api.model
    def create(self, vals):
        """Override create: auto-set state to requested if not provided"""
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('police.forensics.request') or 'New'
        if 'state' not in vals:
            vals['state'] = 'requested'
        return super(PoliceForensicsRequest, self).create(vals)
    
    def write(self, vals):
        """Override write: handle state transitions"""
        result = super(PoliceForensicsRequest, self).write(vals)
        
        # State transitions
        for record in self:
            # created → requested (already handled in create)
            # staff assigned → assigned
            if 'assigned_staff_id' in vals and vals.get('assigned_staff_id') and record.state == 'requested':
                record.state = 'assigned'
            
            # work started / case active → in_progress
            if record.case_id and record.case_id.state == 'in_progress' and record.state == 'assigned':
                record.state = 'in_progress'
            
            # case closed → completed
            if record.case_id and record.case_id.state == 'closed' and record.state != 'completed' and record.state != 'cancelled':
                record.state = 'completed'
        
        return result

