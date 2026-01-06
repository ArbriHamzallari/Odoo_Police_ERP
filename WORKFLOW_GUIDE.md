# Smart Police ERP - Complete Workflow Guide by Arbri Hamzallari

## Overview
This is a comprehensive Police Management System for Odoo 17 that handles incident reporting, case management, officer dispatch, patrols, asset management, and analytics.

---

## Table of Contents
1. [Initial Setup](#initial-setup)
2. [Daily Operations Workflow](#daily-operations-workflow)
3. [Incident to Case Workflow](#incident-to-case-workflow)
4. [Staff Management Workflow](#staff-management-workflow)
5. [Patrol Management Workflow](#patrol-management-workflow)
6. [Asset Management Workflow](#asset-management-workflow)
7. [Automated Processes](#automated-processes)
8. [Best Practices](#best-practices)

---

## Initial Setup

### Step 1: Configure Organization Structure
**Menu: Police ERP → Organization**

1. **Create Police Categories** (e.g., Traffic Police, Public Order Police, Eagles)
   - Set `category_type`: `traffic`, `public_order`, or `eagles`
   - Mark as `active`

2. **Create Headquarters (HQ)**
   - Set location coordinates (lat/lng)
   - Assign to a District
   - Assign Sergeants for each category:
     - `sergeant_traffic_id`
     - `sergeant_public_order_id`
     - `sergeant_eagles_id`

### Step 2: Configure Geography
**Menu: Police ERP → Geography**

1. **Create Districts**
   - Name the district
   - Optionally set boundaries

2. **Create Locations**
   - Assign to a District
   - Set coordinates (lat/lng) for accurate dispatch
   - Add address information

### Step 3: Configure Staff Structure
**Menu: Police ERP → Staff**

1. **Create Ranks**
   - Set `level` (higher = more senior)
   - Examples: Officer (1), Sergeant (5), Lieutenant (10), Captain (15)

2. **Create Shifts**
   - Define `start_time` and `end_time` (decimal hours, e.g., 8.0 = 8:00 AM, 20.5 = 8:30 PM)
   - Examples: Day Shift (8:00-16:00), Night Shift (20:00-4:00)

3. **Create Employees as Officers**
   - Go to **HR → Employees**
   - Mark employee as `is_officer = True`
   - Assign:
     - `badge_no`
     - `rank_id`
     - `home_district_id`
     - `hq_id`
     - `police_category_id` (Traffic, Public Order, or Eagles)
   - Set initial `current_status` (usually `off_shift`)

4. **Create Rosters**
   - **Menu: Police ERP → Staff → Rosters**
   - Create weekly rosters for each HQ/Category
   - Add roster lines:
     - Select `officer_id`
     - Select `shift_id`
     - Set `date`
     - State will auto-update: `planned` → `confirmed` → `completed`

### Step 4: Configure Incident Categories
**Menu: Police ERP → Incidents → Categories**

1. **Create Incident Categories**
   - Set `code` (e.g., "burglary", "traffic_accident", "homicide")
   - Set `police_category`:
     - `traffic` → Traffic Police
     - `order` → Public Order Police
     - `eagles` → Eagles/Shqiponjat
   - This determines which officers get dispatched automatically

2. **Create Keyword Rules** (Optional)
   - Auto-categorize incidents based on description keywords

---

## Daily Operations Workflow

### Morning Routine

#### 1. Officers Check In for Shift
**Menu: HR → Attendance**

- Officers use the standard Odoo Attendance module to check in
- When an officer checks in:
  - Their `current_status` automatically changes to `on_shift`
  - Their roster line state updates from `planned` → `confirmed` (if shift has started)
- Officers are now available for dispatch

#### 2. Review Today's Rosters
**Menu: Police ERP → Staff → Rosters**

- Check roster lines for today
- States:
  - `planned`: Shift scheduled but not started
  - `confirmed`: Officer checked in, shift active
  - `completed`: Shift ended, officer checked out
  - `cancelled`: Shift cancelled

#### 3. Review Active Cases
**Menu: Police ERP → Cases → Cases**

- Check open cases and dispatch assignments
- Monitor officer availability

---

## Incident to Case Workflow

### Step 1: Create Incident Report
**Menu: Police ERP → Incidents → Reports → Create**

**Required Fields:**
- `description`: Detailed description of the incident
- `category_id`: Select incident category (determines which police category responds)
- `priority`: Low (2 officers), Medium (4 officers), High/Urgent (6 officers)
- `location_id`: Select location OR enter `incident_lat`/`incident_lng` directly
- `reported_at`: Timestamp of when incident occurred

**Optional Fields:**
- `reporter_name`, `reporter_phone`, `reporter_email`
- `reporter_type`: Victim, Witness, or Anonymous
- `victims_present`: Check if victims are present
- `injury_possible`: Check if injuries are possible
- `forensics_needed`: Check if forensics are needed

**Auto-Computed Fields:**
- `district_id`: Auto-filled from location
- `hq_id`: Auto-computed from district or nearest by distance
- `police_category`: Auto-filled from incident category
- `needs_medical_help`: Auto-computed from victims/injury/priority
- `needs_forensics`: Auto-computed from category code or manual flag

**State:** `new` (default)

### Step 2: Confirm and Dispatch
Click **"Confirm and Dispatch"** button on the incident report.

**What Happens Automatically:**

1. **Case Creation**
   - Creates a `police.case` record
   - Links to the incident
   - Auto-assigns case leader (sergeant or most senior dispatched officer)
   - Auto-creates initial evidence record
   - Auto-creates people records from reporter information

2. **Officer Dispatch**
   - Finds eligible officers:
     - **ON SHIFT**: Has active attendance (checked in, not checked out)
     - **FREE**: Not assigned to active cases
     - **MATCHING CATEGORY**: Belongs to the correct police category
   - Dispatches based on priority:
     - Low: 2 officers
     - Medium: 4 officers
     - High/Urgent: 6 officers
   - Creates `police.dispatch.assignment` records
   - Calculates distance and ETA
   - Updates officer status to `dispatched`
   - Creates activities/notifications for officers

3. **Medical Request** (if `needs_medical_help = True`)
   - Creates `police.medical.request`
   - State: `requested`
   - Auto-fills location from incident

4. **Forensics Request** (if `needs_forensics = True`)
   - Creates `police.forensics.request`
   - State: `requested`

**State:** Changes to `confirmed`

### Step 3: Officer Actions

#### Officer Arrives on Scene
**Menu: Police ERP → Cases → Dispatch Assignments**

- Officer opens their dispatch assignment
- Clicks **"Mark Arrived"** button
- Updates:
  - `state`: `arrived`
  - `arrival_time`: Current timestamp
  - Officer `current_status`: `on_scene`
  - Case state: `open` → `in_progress` (when first officer arrives)
  - Logs timeline entry

#### Officer Completes Assignment
- Officer clicks **"Complete"** button
- Updates:
  - `state`: `completed`
  - `completion_time`: Current timestamp
  - Officer `current_status`: `available`
  - Logs timeline entry

### Step 4: Case Management

**Menu: Police ERP → Cases → Cases**

#### Add Evidence
**Menu: Police ERP → Cases → Evidence**

- Create evidence records
- Link to case
- Set `evidence_type`, `collected_at`, `collected_by_id`
- Or mark `no_evidence_flag = True` if no evidence

#### Add Witness Statements
**Menu: Police ERP → Cases → Witness Statements**

- Create witness statement
- Link to case
- Enter `witness_name`, `witness_contact`
- Enter `statement_text`
- Or mark `no_witnesses_flag = True` if no witnesses

#### Add Case Tasks
**Menu: Police ERP → Cases → Case Tasks**

- Create tasks for case follow-up
- Assign to officers
- Track completion

#### Add People
**Menu: Police ERP → Cases → People**

- Add victims, suspects, witnesses
- Link to case

#### Medical/Forensics Requests
- Medical requests: Track from `requested` → `dispatched` → `arrived` → `completed`
- Forensics requests: Track from `requested` → `assigned` → `in_progress` → `completed`
- States auto-update when case state changes

### Step 5: Close Case

**Prerequisites (all must be met):**
- Evidence collected OR `no_evidence_flag = True`
- Witness statements taken OR `no_witnesses_flag = True`
- `final_report_summary` filled
- `leader_approval = True`

**Action:**
- Click **"Close Case"** button
- Case state: `closed`
- `closed_at`: Current timestamp
- All related medical/forensics requests auto-completed
- Timeline entry logged

---

## Staff Management Workflow

### Creating Weekly Rosters

1. **Menu: Police ERP → Staff → Rosters**
2. Create a new roster:
   - `name`: "Week of [Date] - [HQ] - [Category]"
   - `hq_id`: Select HQ
   - `police_category_id`: Select category
   - `week_start`: First day of week
   - `week_end`: Last day of week

3. Add roster lines:
   - For each officer/shift/day combination
   - State starts as `planned`

### Roster State Transitions (Automatic)

- **`planned`**: Shift scheduled, not started
- **`confirmed`**: Officer checked in AND shift start time has passed
- **`completed`**: Officer checked out AND shift end time has passed
- **`cancelled`**: Manually cancelled

**Cron Jobs:**
- Auto-updates roster states every 10 minutes
- Auto-checkout attendance after shift end + grace period (default 30 minutes)

### Weekly Roster Rotation

- **Cron Job**: Runs every 7 days
- Automatically rotates roster patterns
- Creates new roster for next week

---

## Patrol Management Workflow

### Step 1: Review Patrol Recommendations
**Menu: Police ERP → Patrols → Recommendations**

- System generates recommendations daily from hotspot analysis
- High-priority hotspots (score ≥ 50) auto-create patrols
- Review and approve recommendations

### Step 2: Create Patrol
**Menu: Police ERP → Patrols → Patrols**

**Manual Creation:**
1. Create patrol:
   - `district_id`: Required
   - `hq_id`: Optional
   - `category_id`: Optional
   - `date_start`: Start time
   - `date_end`: End time
   - `leader_id`: Patrol leader
   - `officer_ids`: Assign officers
   - `route_id`: Optional route

2. State: `draft` → `planned` → `active` → `done`

**From Recommendation:**
- Open recommendation
- Click to create patrol (if not auto-created)
- Patrol auto-links to recommendation

### Step 3: Start Patrol
- Click **"Start"** button
- State: `active`
- Officer statuses: `on_scene` (patrol status)

### Step 4: GPS Logging
**Menu: Police ERP → Patrols → GPS Logs**

- System can log GPS positions during patrol
- Link to patrol via `patrol_id`

### Step 5: Complete Patrol
- Click **"Complete"** button
- State: `done`
- `date_end`: Current timestamp
- Officer statuses: `available`

### Routes and Waypoints
**Menu: Police ERP → Patrols → Routes / Waypoints**

- Create routes with waypoints
- Assign routes to patrols
- Waypoints define patrol path

---

## Asset Management Workflow

### Step 1: Create Assets
**Menu: Police ERP → Assets → Assets**

- Create police assets (vehicles, equipment, etc.)
- Set asset type, serial number, location

### Step 2: Assign Assets
**Menu: Police ERP → Assets → Assignments**

- Assign assets to officers
- Track assignment dates
- Monitor asset usage

### Step 3: Maintenance Plans
**Menu: Police ERP → Assets → Maintenance Plans**

- Create maintenance schedules
- System sends reminders (daily cron job)
- Track maintenance history

---

## Automated Processes

### Cron Jobs (Scheduled Tasks)

1. **Weekly Roster Rotation** (Every 7 days)
   - Rotates roster patterns

2. **Auto-checkout Attendance** (Every 15 minutes)
   - Auto-checks out officers past shift end + grace period

3. **Auto-update Roster States** (Every 10 minutes)
   - Updates roster line states based on attendance

4. **Daily Asset Maintenance Reminders** (Daily)
   - Sends maintenance reminders

5. **Daily Hotspot Computation** (Daily)
   - Analyzes incidents to identify hotspots
   - Creates hotspot buckets

6. **Daily Patrol Recommendations** (Daily)
   - Generates patrol recommendations from hotspots
   - Auto-creates patrols for high-priority hotspots (score ≥ 50)

7. **Monthly Performance Calculation** (1st of month)
   - Calculates officer performance metrics

---

## Best Practices

### 1. Incident Reporting
- Always select the correct incident category (affects auto-dispatch)
- Enter accurate location coordinates for distance/ETA calculation
- Mark medical/forensics flags accurately

### 2. Officer Management
- Ensure officers check in/out via Attendance module
- Keep officer coordinates updated for accurate dispatch
- Assign officers to correct police categories

### 3. Case Management
- Regularly update case tasks
- Collect evidence and witness statements promptly
- Fill final report summary before closing

### 4. Dispatch
- Monitor dispatch assignments regularly
- Officers should mark "Arrived" and "Complete" promptly
- System auto-dispatches, but manual override available

### 5. Rosters
- Create rosters at least 1 week in advance
- Ensure officers are assigned to correct shifts
- Monitor roster state transitions

### 6. Patrols
- Review patrol recommendations daily
- Create patrols from high-priority hotspots
- Complete patrols to free up officers

### 7. Assets
- Schedule regular maintenance
- Track asset assignments
- Update asset locations

---

## Key Relationships

```
Incident Report
    ↓ (action_confirm_and_dispatch)
    ├─→ Case (auto-created)
    │   ├─→ Dispatch Assignments (auto-created)
    │   ├─→ Evidence (auto-created initial)
    │   ├─→ People (auto-created from reporter)
    │   ├─→ Medical Request (if needed)
    │   └─→ Forensics Request (if needed)
    │
    └─→ Officer Status Updates
        └─→ Attendance Check-in/Check-out
            └─→ Roster State Updates
```

---

## Troubleshooting

### Officers Not Being Dispatched
1. Check officer is `on_shift` (has active attendance)
2. Check officer is `available` (not assigned to active cases)
3. Check officer's `police_category_id` matches incident category
4. Check incident category has `police_category` set

### Cases Not Closing
1. Verify all prerequisites:
   - Evidence OR `no_evidence_flag`
   - Witnesses OR `no_witnesses_flag`
   - `final_report_summary` filled
   - `leader_approval = True`

### Rosters Not Updating
1. Check cron jobs are active
2. Verify officer attendance records
3. Check shift times are correct

### Hotspots Not Generating
1. Ensure incidents have location coordinates
2. Check hotspot computation cron job is active
3. Verify incident dates are recent

---

## Quick Reference

### Main Menus
- **Organization**: Categories, Headquarters
- **Geography**: Districts, Locations
- **Incidents**: Reports, Categories, Keyword Rules
- **Cases**: Cases, Dispatch Assignments, Tasks, Evidence, People, Witness Statements, Medical/Forensics Requests
- **Patrols**: Patrols, Recommendations, Routes, Waypoints, GPS Logs
- **Staff**: Ranks, Shifts, Rosters, Performance
- **Assets**: Assets, Assignments, Maintenance Plans
- **Analytics**: Hotspot Buckets

### Key States

**Incident Report:**
- `new` → `confirmed` → `closed` / `rejected`

**Case:**
- `open` → `in_progress` → `closed`

**Dispatch Assignment:**
- `dispatched` → `arrived` → `completed`

**Roster Line:**
- `planned` → `confirmed` → `completed`

**Patrol:**
- `draft` → `planned` → `active` → `done`

---

## Summary

The Smart Police ERP system automates the entire workflow from incident reporting to case closure:

1. **Incident Reported** → System creates case and auto-dispatches officers
2. **Officers Respond** → Track arrival and completion
3. **Case Management** → Collect evidence, statements, manage tasks
4. **Case Closure** → Complete all requirements and close

The system uses attendance records to determine officer availability, automatically dispatches based on priority and category, and tracks everything through to case closure.

