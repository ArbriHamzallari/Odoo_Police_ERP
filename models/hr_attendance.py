# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from datetime import datetime, timedelta


class HrAttendance(models.Model):
    _inherit = 'hr.attendance'
    
    @api.model
    def _cron_auto_checkout_attendance(self):
        """Auto-checkout officers who are past shift end time + grace period"""
        grace_minutes = int(self.env['ir.config_parameter'].sudo().get_param('police.attendance.grace_period_minutes', '30'))
        
        # Get all checked-in attendances without checkout
        checked_in = self.search([
            ('check_out', '=', False),
        ])
        
        for attendance in checked_in:
            employee = attendance.employee_id
            if not employee.is_officer:
                continue
            
            # Get today's roster line
            today = fields.Date.today()
            roster = self.env['police.roster.line'].search([
                ('officer_id', '=', employee.id),
                ('date', '=', today),
            ], limit=1)
            
            if not roster or not roster.shift_id:
                continue
            
            # Calculate shift end time
            check_in_time = attendance.check_in
            shift_start_hour = int(roster.shift_id.start_time)
            shift_start_minute = int((roster.shift_id.start_time - shift_start_hour) * 60)
            shift_end_hour = int(roster.shift_id.end_time)
            shift_end_minute = int((roster.shift_id.end_time - shift_end_hour) * 60)
            
            # Create datetime for shift end
            shift_end = check_in_time.replace(hour=shift_end_hour, minute=shift_end_minute, second=0)
            if shift_end < check_in_time:
                # Shift spans midnight
                shift_end += timedelta(days=1)
            
            grace_period_end = shift_end + timedelta(minutes=grace_minutes)
            
            # If current time > grace period end, auto-checkout
            if fields.Datetime.now() > grace_period_end:
                attendance.write({
                    'check_out': fields.Datetime.now(),
                })
                
                # Log activity if officer was dispatched but never checked in
                if employee.current_status == 'dispatched':
                    employee.activity_schedule(
                        'mail.mail_activity_data_todo',
                        summary='Attendance Check Required',
                        note=f'Officer was dispatched but attendance not properly recorded for {today}'
                    )
    
    @api.model
    def create(self, vals):
        """Override create to update employee status and trigger roster state re-evaluation"""
        result = super(HrAttendance, self).create(vals)
        if result.employee_id and result.employee_id.is_officer:
            # Update employee status based on attendance
            result._update_employee_status()
            # Re-evaluate roster state for this employee
            result._trigger_roster_state_update()
        return result
    
    def write(self, vals):
        """Override write to update employee status and trigger roster state re-evaluation"""
        result = super(HrAttendance, self).write(vals)
        if 'check_in' in vals or 'check_out' in vals:
            for attendance in self:
                if attendance.employee_id and attendance.employee_id.is_officer:
                    # Update employee status based on attendance
                    attendance._update_employee_status()
                    # Re-evaluate roster state for this employee
                    attendance._trigger_roster_state_update()
        return result
    
    def _update_employee_status(self):
        """Update employee current_status based on attendance check-in/check-out"""
        self.ensure_one()
        if not self.employee_id or not self.employee_id.is_officer:
            return
        
        # Check if employee has active attendance (check-in but no check-out)
        active_attendance = self.env['hr.attendance'].search([
            ('employee_id', '=', self.employee_id.id),
            ('check_in', '!=', False),
            ('check_out', '=', False),
        ], limit=1)
        
        if active_attendance:
            # Employee is checked in → set status to "On Shift"
            if self.employee_id.current_status != 'on_shift':
                self.employee_id.write({'current_status': 'on_shift'})
        else:
            # No active attendance → set status to "Off Shift" if currently on_shift
            if self.employee_id.current_status == 'on_shift':
                self.employee_id.write({'current_status': 'off_shift'})
    
    def _trigger_roster_state_update(self):
        """Trigger roster state re-evaluation for this attendance's employee"""
        self.ensure_one()
        if not self.employee_id or not self.employee_id.is_officer:
            return
        
        # Get today's roster line for this employee
        today = fields.Date.today()
        roster_line = self.env['police.roster.line'].search([
            ('officer_id', '=', self.employee_id.id),
            ('date', '=', today),
            ('state', 'in', ['planned', 'confirmed']),
        ], limit=1)
        
        if roster_line:
            roster_line._evaluate_state()

