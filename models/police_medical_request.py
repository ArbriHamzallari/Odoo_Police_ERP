# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class PoliceMedicalRequest(models.Model):
    _name = 'police.medical.request'
    _description = 'Medical Request'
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
    location_lat = fields.Float(string='Location Latitude', digits=(10, 7))
    location_lng = fields.Float(string='Location Longitude', digits=(10, 7))
    location_address = fields.Text(string='Location Address')
    
    state = fields.Selection([
        ('requested', 'Requested'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='State', default='requested', tracking=True)
    
    notes = fields.Text(string='Notes')
    coordinates_message = fields.Text(string='Coordinates Message', compute='_compute_coordinates_message', store=False)
    
    @api.depends('location_lat', 'location_lng')
    def _compute_coordinates_message(self):
        for record in self:
            if record.location_lat and record.location_lng:
                record.coordinates_message = f"Emergency Location: {record.location_lat}, {record.location_lng}\nAddress: {record.location_address or 'N/A'}"
            else:
                record.coordinates_message = 'Location not specified'
    
    @api.model
    def create(self, vals):
        """Override create: auto-set state to requested if not provided, auto-fill location from case"""
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('police.medical.request') or 'New'
        if 'state' not in vals:
            vals['state'] = 'requested'
        
        # Auto-fill location from case if not provided
        if vals.get('case_id') and not (vals.get('location_lat') and vals.get('location_lng')):
            case = self.env['police.case'].browse(vals['case_id'])
            if case.incident_id:
                if not vals.get('location_lat'):
                    vals['location_lat'] = case.incident_id.incident_lat or (case.location_id.lat if case.location_id else None)
                if not vals.get('location_lng'):
                    vals['location_lng'] = case.incident_id.incident_lng or (case.location_id.lng if case.location_id else None)
                if not vals.get('location_address'):
                    vals['location_address'] = case.location_id.address if case.location_id else ''
        
        return super(PoliceMedicalRequest, self).create(vals)
    
    def write(self, vals):
        """Override write: handle state transitions"""
        result = super(PoliceMedicalRequest, self).write(vals)
        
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

