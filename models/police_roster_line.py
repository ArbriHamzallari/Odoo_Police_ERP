# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import timedelta, datetime, time


class PoliceRosterLine(models.Model):
    _name = 'police.roster.line'
    _description = 'Roster Line'

    roster_id = fields.Many2one('police.roster', string='Roster', ondelete='cascade')
    station_id = fields.Many2one('police.hq', string='Station', required=True, ondelete='restrict', 
                                 help='Police Headquarters/Station')
    officer_id = fields.Many2one('hr.employee', string='Officer', required=True, 
                                domain="[('is_officer', '=', True), ('hq_id', '=', station_id)]", 
                                ondelete='restrict')
    
    @api.model
    def default_get(self, fields_list):
        """Set default station from roster if available"""
        res = super(PoliceRosterLine, self).default_get(fields_list)
        if 'station_id' in fields_list and not res.get('station_id'):
            # Try to get from context (roster form)
            if self.env.context.get('default_roster_id'):
                roster = self.env['police.roster'].browse(self.env.context['default_roster_id'])
                if roster and roster.hq_id:
                    res['station_id'] = roster.hq_id.id
        return res
    shift_id = fields.Many2one('police.shift', string='Shift', required=True, ondelete='restrict')
    date = fields.Date(string='Date', required=True, index=True)
    week_start = fields.Date(string='Week Start', compute='_compute_week_start', store=True, help='Monday of the week')
    week_end = fields.Date(string='Week End', compute='_compute_week_start', store=True, help='Sunday of the week')
    state = fields.Selection([
        ('planned', 'Planned'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='State', default='planned')

    _sql_constraints = [
        ('officer_date_uniq', 'unique(officer_id, date)', 'An officer can only have one roster entry per date!'),
    ]
    
    @api.depends('date')
    def _compute_week_start(self):
        for record in self:
            if record.date:
                # Get Monday of the week
                days_since_monday = record.date.weekday()
                record.week_start = record.date - timedelta(days=days_since_monday)
                record.week_end = record.week_start + timedelta(days=6)
            else:
                record.week_start = False
                record.week_end = False
    
    @api.onchange('station_id')
    def _onchange_station_id(self):
        """Filter officers by station and clear officer if not in station"""
        if self.station_id:
            # Domain is already set, but clear officer if not in station
            if self.officer_id and self.officer_id.hq_id != self.station_id:
                self.officer_id = False
        else:
            self.officer_id = False
    
    @api.onchange('roster_id')
    def _onchange_roster_id(self):
        """Auto-set station from roster if available"""
        if self.roster_id and self.roster_id.hq_id and not self.station_id:
            self.station_id = self.roster_id.hq_id
    
    @api.constrains('officer_id', 'station_id')
    def _check_officer_station_match(self):
        """Server-side validation: Officer must be assigned to the selected station"""
        for record in self:
            if record.officer_id and record.station_id:
                if record.officer_id.hq_id != record.station_id:
                    raise ValidationError(_('Officer must be assigned to the selected station (HQ).'))
    
    def _get_shift_datetime_range(self):
        """Helper: Get shift start and end datetime for this roster line"""
        self.ensure_one()
        if not self.shift_id or not self.date:
            return None, None
        
        # Convert float time to hours and minutes
        start_hour = int(self.shift_id.start_time)
        start_minute = int((self.shift_id.start_time - start_hour) * 60)
        end_hour = int(self.shift_id.end_time)
        end_minute = int((self.shift_id.end_time - end_hour) * 60)
        
        # Create datetime objects
        shift_start = datetime.combine(self.date, time(start_hour, start_minute))
        shift_end = datetime.combine(self.date, time(end_hour, end_minute))
        
        # Handle shifts that span midnight
        if shift_end < shift_start:
            shift_end += timedelta(days=1)
        
        return shift_start, shift_end
    
    def _get_attendance_for_shift(self):
        """Helper: Get attendance record for this roster line's shift"""
        self.ensure_one()
        if not self.officer_id or not self.date:
            return self.env['hr.attendance']
        
        shift_start, shift_end = self._get_shift_datetime_range()
        if not shift_start or not shift_end:
            return self.env['hr.attendance']
        
        # Find attendance records that overlap with shift time
        # Check for check-in during shift or before shift end
        attendances = self.env['hr.attendance'].search([
            ('employee_id', '=', self.officer_id.id),
            ('check_in', '>=', shift_start),
            ('check_in', '<=', shift_end + timedelta(hours=1)),  # Allow 1 hour grace
        ], order='check_in desc', limit=1)
        
        return attendances
    
    def _evaluate_state(self):
        """Evaluate and update roster line state based on shift and attendance"""
        for record in self:
            if record.state in ('cancelled', 'completed'):
                continue
            
            shift_start, shift_end = record._get_shift_datetime_range()
            if not shift_start or not shift_end:
                continue
            
            now = fields.Datetime.now()
            attendance = record._get_attendance_for_shift()
            
            # State: Planned → can become confirmed if shift started and attendance exists
            if record.state == 'planned':
                if attendance and attendance.check_in and now >= shift_start:
                    record.state = 'confirmed'
            
            # State: Confirmed → can become completed if shift ended + attendance check-out exists
            elif record.state == 'confirmed':
                if attendance and attendance.check_out:
                    # Check if shift has ended (either by time or by check-out after shift end)
                    if now >= shift_end or attendance.check_out >= shift_end:
                        record.state = 'completed'
                elif not attendance or not attendance.check_in:
                    # No attendance yet, but shift has started - keep as confirmed if attendance exists
                    # If no attendance at all, might need to revert to planned, but we'll keep confirmed
                    pass
    
    @api.model
    def _cron_auto_update_roster_states(self):
        """CRON job: Auto-update roster line states based on attendance (every 5-10 minutes)"""
        # Get all roster lines that are not completed or cancelled
        roster_lines = self.search([
            ('state', 'in', ['planned', 'confirmed']),
            ('date', '<=', fields.Date.today()),
        ])
        
        for roster_line in roster_lines:
            roster_line._evaluate_state()
    
    @api.model
    def _cron_weekly_roster_rotation(self):
        """Weekly roster rotation: flip officers between morning and evening shifts"""
        # Get morning and evening shifts
        morning_shift = self.env['police.shift'].search([('name', 'ilike', 'morning')], limit=1)
        evening_shift = self.env['police.shift'].search([('name', 'ilike', 'evening')], limit=1)
        
        if not morning_shift or not evening_shift:
            return
        
        # Get upcoming week
        today = fields.Date.today()
        days_since_monday = today.weekday()
        next_monday = today + timedelta(days=(7 - days_since_monday))
        next_sunday = next_monday + timedelta(days=6)
        
        # Get current week rosters
        current_week_start = today - timedelta(days=days_since_monday)
        current_rosters = self.search([
            ('week_start', '=', current_week_start),
            ('state', '=', 'confirmed'),
        ])
        
        # Flip shifts
        for roster in current_rosters:
            new_shift = evening_shift if roster.shift_id == morning_shift else morning_shift
            
            # Create roster for next week with flipped shift
            self.create({
                'officer_id': roster.officer_id.id,
                'shift_id': new_shift.id,
                'station_id': roster.station_id.id if roster.station_id else False,
                'date': next_monday,  # Start with Monday
                'week_start': next_monday,
                'week_end': next_sunday,
                'state': 'planned',
            })


