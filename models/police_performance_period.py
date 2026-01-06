# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from dateutil.relativedelta import relativedelta
from datetime import date


class PolicePerformancePeriod(models.Model):
    _name = 'police.performance.period'
    _description = 'Performance Period'

    officer_id = fields.Many2one('hr.employee', string='Officer', required=True, domain=[('is_officer', '=', True)], ondelete='restrict')
    month = fields.Integer(string='Month', required=True)
    year = fields.Integer(string='Year', required=True)
    
    cases_assigned_count = fields.Integer(string='Cases Assigned', default=0)
    cases_closed_count = fields.Integer(string='Cases Closed', default=0)
    incidents_resolved = fields.Integer(string='Incidents Resolved', default=0)
    patrols_completed = fields.Integer(string='Patrols Completed', default=0)
    avg_response_time_minutes = fields.Float(string='Average Response Time (minutes)', default=0.0)
    evidence_items_collected = fields.Integer(string='Evidence Items Collected', default=0)
    witness_statements_taken = fields.Integer(string='Witness Statements Taken', default=0)
    reports_submitted_count = fields.Integer(string='Reports Submitted', default=0)
    late_checkins_count = fields.Integer(string='Late Check-ins', default=0)
    missed_checkouts_count = fields.Integer(string='Missed Check-outs', default=0)
    
    score = fields.Float(string='Performance Score', compute='_compute_score', store=True)
    promotion_suggested = fields.Boolean(string='Promotion Suggested', default=False)

    @api.depends('cases_closed_count', 'incidents_resolved', 'patrols_completed', 'avg_response_time_minutes', 
                 'evidence_items_collected', 'witness_statements_taken', 'reports_submitted_count',
                 'late_checkins_count', 'missed_checkouts_count')
    def _compute_score(self):
        for record in self:
            # Editable scoring formula (can be configured via system parameters)
            closed_cases_weight = float(self.env['ir.config_parameter'].sudo().get_param('police.performance.cases_weight', '10'))
            evidence_weight = float(self.env['ir.config_parameter'].sudo().get_param('police.performance.evidence_weight', '5'))
            statements_weight = float(self.env['ir.config_parameter'].sudo().get_param('police.performance.statements_weight', '3'))
            response_time_penalty = float(self.env['ir.config_parameter'].sudo().get_param('police.performance.response_penalty', '0.1'))
            attendance_penalty = float(self.env['ir.config_parameter'].sudo().get_param('police.performance.attendance_penalty', '2'))
            
            positive_score = (
                record.cases_closed_count * closed_cases_weight +
                record.evidence_items_collected * evidence_weight +
                record.witness_statements_taken * statements_weight +
                record.patrols_completed * 2 +
                record.reports_submitted_count * 1
            )
            
            negative_score = (
                record.avg_response_time_minutes * response_time_penalty +
                (record.late_checkins_count + record.missed_checkouts_count) * attendance_penalty
            )
            
            record.score = max(0, positive_score - negative_score)
    
    @api.model
    def _cron_monthly_performance(self):
        """Monthly performance calculation for previous month"""
        today = fields.Date.today()
        # Previous month
        if today.month == 1:
            prev_month = 12
            prev_year = today.year - 1
        else:
            prev_month = today.month - 1
            prev_year = today.year
        
        # Get all officers
        officers = self.env['hr.employee'].search([('is_officer', '=', True)])
        
        for officer in officers:
            # Check if period already exists
            period = self.search([
                ('officer_id', '=', officer.id),
                ('month', '=', prev_month),
                ('year', '=', prev_year),
            ], limit=1)
            
            if not period:
                period = self.create({
                    'officer_id': officer.id,
                    'month': prev_month,
                    'year': prev_year,
                })
            
            # Compute statistics
            period._compute_statistics()
            
            # Check promotion threshold
            threshold = float(self.env['ir.config_parameter'].sudo().get_param('police.performance.promotion_threshold', '100.0'))
            if period.score >= threshold and not period.promotion_suggested:
                period.promotion_suggested = True
                # Create activity for HR and Sergeant
                period.activity_schedule(
                    'mail.mail_activity_data_todo',
                    summary='Promotion Consideration',
                    note=f'Officer {officer.name} achieved score of {period.score:.2f} for {prev_month}/{prev_year}. Consider promotion.'
                )
    
    def _compute_statistics(self):
        """Compute all statistics for this period"""
        from datetime import date
        month_start = date(self.year, self.month, 1)
        month_end = month_start + relativedelta(months=1) - relativedelta(days=1)
        
        officer = self.officer_id
        
        # Cases assigned
        cases = self.env['police.case'].search([
            ('assigned_officer_ids', 'in', [officer.id]),
            ('opened_at', '>=', month_start),
            ('opened_at', '<=', month_end),
        ])
        self.cases_assigned_count = len(cases)
        
        # Cases closed
        closed_cases = cases.filtered(lambda c: c.state == 'closed' and c.closed_at and month_start <= c.closed_at.date() <= month_end)
        self.cases_closed_count = len(closed_cases)
        
        # Dispatch assignments
        dispatches = self.env['police.dispatch.assignment'].search([
            ('officer_id', '=', officer.id),
            ('dispatch_time', '>=', month_start),
            ('dispatch_time', '<=', month_end),
        ])
        
        # Average response time
        response_times = []
        for dispatch in dispatches:
            if dispatch.arrival_time and dispatch.dispatch_time:
                delta = dispatch.arrival_time - dispatch.dispatch_time
                response_times.append(delta.total_seconds() / 60.0)  # Convert to minutes
        
        self.avg_response_time_minutes = sum(response_times) / len(response_times) if response_times else 0.0
        
        # Evidence collected
        evidence = self.env['police.evidence'].search([
            ('collected_by_id', '=', officer.id),
            ('collected_at', '>=', month_start),
            ('collected_at', '<=', month_end),
        ])
        self.evidence_items_collected = len(evidence)
        
        # Witness statements
        statements = self.env['police.witness.statement'].search([
            ('taken_by_id', '=', officer.id),
            ('taken_at', '>=', month_start),
            ('taken_at', '<=', month_end),
        ])
        self.witness_statements_taken = len(statements)
        
        # Reports submitted (from dispatch assignments)
        reports_submitted = dispatches.filtered(lambda d: d.state == 'report_submitted')
        self.reports_submitted_count = len(reports_submitted)
        
        # Attendance (simplified - would need hr_attendance integration)
        self.late_checkins_count = 0  # TODO: implement
        self.missed_checkouts_count = 0  # TODO: implement

    _sql_constraints = [
        ('officer_month_year_uniq', 'unique(officer_id, month, year)', 'A performance period already exists for this officer, month, and year!'),
    ]


