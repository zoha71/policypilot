from pathlib import Path
from typing import Dict, List, Tuple
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.config import SAMPLES_DIR

SAMPLE_PDF_FILENAME = "AetherGrid_IT_Employee_Policy_30Page.pdf"
SAMPLE_PDF_PATH = SAMPLES_DIR / SAMPLE_PDF_FILENAME


def _build_pages_content() -> List[Dict]:
    """30 pages of wholly synthetic IT company policy & commercial compliance handbook."""
    return [
        # Page 1
        {
            "section": "Document Control & Governance Notice",
            "title": "AetherGrid Technologies Pvt. Ltd. — Employee Policy & Compliance Handbook (v4.2)",
            "clauses": [
                ("0.1 Corporate Profile", "AetherGrid Technologies Pvt. Ltd. is a fictional enterprise software and cloud infrastructure engineering firm headquartered at Horizon Tech Park, Electronic City Phase II, Bengaluru, Karnataka 560100, India. Effective Date: 1 January 2026."),
                ("0.2 Scope & Applicability", "This handbook governs all full-time employees, probationary staff, fixed-term contractors, and approved vendors engaged by AetherGrid Technologies across Indian and remote work locations."),
                ("0.3 Compliance Authority & Non-Legal-Advice Notice", "This document is issued jointly by People Operations and Compliance Governance under Rohan Deshmukh (VP People Operations) and Kavya Subramanian (Chief Compliance Officer). Summaries or automated lookups of this policy do not constitute formal legal advice."),
                ("0.4 Mandatory Annual Acknowledgment", "Every covered employee must digitally acknowledge receipt of this handbook within 14 calendar days of onboarding and following any material annual revision."),
            ],
        },
        # Page 2
        {
            "section": "Section 1 — Employee Information, Onboarding & Classification",
            "title": "Employment Classification, Probation & Identity Verification",
            "clauses": [
                ("1.1 Employment Grades", "Employees are classified into Engineering & Corporate Grades L1 through L9. Grades L1 to L3 are non-exempt operational roles; Grades L4 to L6 are mid-to-senior individual contributors and managers; Grades L7 to L9 constitute senior leadership."),
                ("1.2 Probationary Period", "All newly hired full-time employees undergo a mandatory probationary period of 90 calendar days from their date of joining. Management may extend probation once by up to 60 additional calendar days with written performance feedback."),
                ("1.3 Background Verification", "Employment offers are conditional upon satisfactory completion of identity, academic, and prior employment background verification within 15 business days of joining. Material falsification of credentials results in immediate rescission of employment."),
                ("1.4 Corporate Identification & Access Badges", "Employees must wear their RFID corporate identification badge visibly at all times inside Bengaluru campus premises and report lost badges to Campus Security within 2 hours."),
            ],
        },
        # Page 3
        {
            "section": "Section 2 — Working Hours & Core Schedule",
            "title": "Standard Working Hours, Core Collaboration Window & Overtime",
            "clauses": [
                ("2.1 Standard Workweek", "The standard full-time workweek at AetherGrid Technologies is 40 hours per week, Monday through Friday, from 9:30 AM to 6:30 PM IST, including a mandatory 60-minute unpaid lunch break."),
                ("2.2 Core Collaboration Hours", "All employees, whether working on-site or remotely, must remain actively reachable during core collaboration hours from 11:00 AM to 4:00 PM IST on working days."),
                ("2.3 Flexible Start Window", "Employees in Grades L4 and above may adjust their start time between 8:30 AM and 10:30 AM IST provided they complete 8 net working hours daily and attend all scheduled standups."),
                ("2.4 Overtime Compensation", "Non-exempt employees in Grades L1 through L3 who work approved overtime exceeding 40 hours in a week are compensated at 1.5 times their base hourly rate. Overtime requires written manager pre-approval in the Workforce Portal."),
            ],
        },
        # Page 4
        {
            "section": "Section 3 — Attendance, Punctuality & Absence Reporting",
            "title": "Timekeeping, Grace Window & Unapproved Absence",
            "clauses": [
                ("3.1 Daily Check-In Requirement", "On-site employees record attendance via campus biometric turnstiles, and remote employees log check-in through the SSO Workforce Portal no later than 10:00 AM IST."),
                ("3.2 Punctuality Grace Period", "A grace period of 15 minutes past the scheduled start time is permitted up to a maximum of 3 instances per calendar month. Exceeding 3 late arrivals in a month deducts 0.5 day of Casual Leave."),
                ("3.3 Planned & Unplanned Absence Notification", "Employees experiencing unexpected illness or emergencies must notify their reporting manager via the HR portal or official messaging channel within 2 hours of shift start."),
                ("3.4 Job Abandonment & Show-Cause", "Unapproved absence for more than 3 consecutive working days without prior intimation triggers a formal written show-cause notice sent to the employee's registered email and residential address."),
            ],
        },
        # Page 5
        {
            "section": "Section 4 — Leave Policies: Annual Privilege Leave",
            "title": "Paid Annual Leave, Accrual, Carry-Forward & Encashment",
            "clauses": [
                ("4.1 Annual Paid Privilege Leave Entitlement", "Full-time employees are entitled to 24 days of paid Annual Privilege Leave per calendar year, accrued evenly at 2.0 days per completed month of service."),
                ("4.2 Advance Approval for Extended Leave", "Privilege leave requests exceeding 4 consecutive working days must be submitted in the HR portal at least 14 calendar days in advance for manager scheduling approval."),
                ("4.3 Leave Carry-Forward Limit", "A maximum of 10 unused Privilege Leave days may be carried forward into the subsequent calendar year. Unused Privilege Leave above the 10-day carry-forward cap lapses on 31 December."),
                ("4.4 Leave Encashment Policy", "Privilege Leave encashment is permitted only upon full and final separation from the company, capped at a maximum of 30 accumulated days calculated on basic salary."),
            ],
        },
        # Page 6
        {
            "section": "Section 5 — Sick, Casual, Parental & Bereavement Leave",
            "title": "Health, Family & Statutory Leave Provisions",
            "clauses": [
                ("5.1 Paid Sick Leave", "Employees receive 12 days of paid Sick Leave annually, credited in full on 1 January. Any sick leave exceeding 2 consecutive working days requires a registered medical practitioner certificate."),
                ("5.2 Casual Leave", "Employees are granted 6 days of paid Casual Leave per calendar year for urgent personal matters. Casual Leave cannot be carried forward or encashed."),
                ("5.3 Maternity & Paternity Leave", "Eligible female employees receive 26 weeks of paid Maternity Leave in accordance with statutory norms. Male and adoptive parents receive 15 working days of paid Paternity Leave within 6 months of childbirth or adoption."),
                ("5.4 Bereavement & Jury Duty Leave", "Up to 5 working days of paid Bereavement Leave are granted upon the passing of an immediate family member (parent, spouse, child, or sibling)."),
            ],
        },
        # Page 7
        {
            "section": "Section 6 — Payment & Compensation Terms",
            "title": "Payroll Schedule, Deductions, Bonus & Statutory Benefits",
            "clauses": [
                ("6.1 Monthly Payroll Disbursement", "Employee salaries are disbursed in Indian Rupees (INR) on the last working day of each calendar month via NEFT or IMPS directly to the employee's verified bank account."),
                ("6.2 Performance Variable Bonus", "Eligible employees participate in the annual performance bonus plan, calculated against individual OKRs and company EBITDA targets, and paid in the April payroll cycle following fiscal year close."),
                ("6.3 Provident Fund & Statutory Deductions", "AetherGrid deducts 12% of basic pay toward the Employees' Provident Fund (EPF) matched equally by the employer, alongside applicable income tax (TDS) and Professional Tax."),
                ("6.4 Gratuity Eligibility", "Employees completing at least 5 years of continuous full-time service are eligible for statutory Gratuity computed under the Payment of Gratuity Act, 1972."),
            ],
        },
        # Page 8
        {
            "section": "Section 7 — Vendor & Contractor Payment Conditions",
            "title": "Invoicing, Net-30 Settlement, Late Fees & Withholding",
            "clauses": [
                ("7.1 Standard Vendor Payment Terms", "All approved vendor and contractor invoices shall be settled within 30 calendar days (Net 30) from the date of receipt of a valid, undisputed GST-compliant invoice."),
                ("7.2 Late Payment Interest", "Undisputed commercial invoices remaining unpaid beyond 45 calendar days from verified receipt accrue simple late payment interest at 1.5% per month until settlement."),
                ("7.3 Milestone Holdback & UAT", "For fixed-price implementation contracts exceeding INR 10,00,000, AetherGrid retains a 10% milestone holdback released within 15 business days of formal User Acceptance Testing (UAT) sign-off."),
                ("7.4 Tax Deduction at Source (TDS)", "Finance deducts 10% TDS under Section 194J on professional and technical contractor services unless a valid lower-deduction certificate issued by tax authorities is furnished prior to invoicing."),
            ],
        },
        # Page 9
        {
            "section": "Section 8 — Reimbursements & Travel Expense Procedure",
            "title": "Expense Submission Deadlines, Caps & Approval Workflow",
            "clauses": [
                ("8.1 Reimbursement Submission Procedure", "All business travel and out-of-pocket expense claims must be submitted through the FinOps Expense Portal within 15 calendar days of incurring the expense, accompanied by itemized GST-compliant receipts."),
                ("8.2 Reimbursement Approval Timeline", "Submitted expense claims undergo reporting-manager verification followed by Finance audit, with approved reimbursements credited to the employee's payroll bank account within 7 business days of final Finance sign-off."),
                ("8.3 Domestic & International Meal Caps", "Daily meal reimbursement during approved business travel is capped at INR 800 per day for domestic Indian travel and INR 1,800 per day equivalent for international travel; alcohol expenses are non-reimbursable."),
                ("8.4 Home Broadband Allowance", "Confirmed employees working under hybrid or remote schedules receive a monthly home broadband reimbursement of up to INR 1,500 upon uploading the monthly ISP tax invoice."),
            ],
        },
        # Page 10
        {
            "section": "Section 9 — Employee Benefits & Wellness Programs",
            "title": "Health Insurance, Term Life, Learning & Wellness Stipends",
            "clauses": [
                ("9.1 Group Medical Insurance", "AetherGrid provides a cashless Group Medical Insurance policy with coverage of INR 7,00,000 per annum on a family floater basis covering the employee, spouse, and up to two dependent children."),
                ("9.2 Group Term Life & Accident Cover", "All full-time employees are covered from day one under a Group Term Life and Personal Accident policy valued at 3 times their annual fixed Cost to Company (CTC)."),
                ("9.3 Annual Learning & Certification Budget", "Confirmed employees may claim up to INR 35,000 per fiscal year toward approved cloud certifications, technical workshops, and accredited online courses upon passing certification exams."),
                ("9.4 Preventive Wellness Stipend", "Employees receive an annual wellness stipend of INR 12,000 for preventive health checkups, ergonomic home furniture, or fitness memberships."),
            ],
        },
        # Page 11
        {
            "section": "Section 10 — Remote Working & Hybrid Policy",
            "title": "Hybrid Attendance Ratio, Ergonomics & Work-From-Anywhere",
            "clauses": [
                ("10.1 Hybrid Working Model", "Employees are permitted to work under a structured hybrid model requiring a minimum of 3 days per week on-site at the Bengaluru campus (Tuesday, Wednesday, and Thursday) and up to 2 days remote per week."),
                ("10.2 Exception for Fully Remote Roles", "Fully remote work arrangements require written approval from both the Business Unit Vice President and People Operations, plus a signed ergonomic workspace and high-speed fiber attestation."),
                ("10.3 Temporary Work-From-Anywhere (WFA)", "Confirmed employees in good standing may request up to 14 calendar days per calendar year of temporary Work-From-Anywhere from an approved domestic or international location, subject to Information Security clearance."),
                ("10.4 Remote Connectivity & Equipment Care", "Employees working remotely must maintain a minimum 50 Mbps stable broadband connection and use only company-issued encrypted laptops for all corporate repositories."),
            ],
        },
        # Page 12
        {
            "section": "Section 11 — Confidentiality & Non-Disclosure Obligations",
            "title": "Protection of Trade Secrets, Survival & Breach Consequences",
            "clauses": [
                ("11.1 Definition of Confidential Information", "Confidential Information includes all proprietary source code, system architecture diagrams, customer lists, pricing schedules, unreleased product roadmaps, financial projections, and employee personal records."),
                ("11.2 Duty of Non-Disclosure", "Employees and contractors shall not disclose, copy, publish, or use Confidential Information for personal gain or external third parties during engagement or at any time thereafter."),
                ("11.3 Post-Termination Survival", "Confidentiality obligations survive the termination or expiration of employment or vendor engagement for a strict period of 5 years, and indefinitely for protected trade secrets."),
                ("11.4 Consequences of Confidentiality Breach", "If an employee breaches confidentiality, AetherGrid may impose immediate termination for cause without notice or severance, seek civil injunctive relief, and pursue recovery of documented liquidated damages."),
            ],
        },
        # Page 13
        {
            "section": "Section 12 — Intellectual Property & Inventions Assignment",
            "title": "Work Product Ownership, Open-Source Rules & Prior Inventions",
            "clauses": [
                ("12.1 Ownership of Work Product", "All software code, algorithms, inventions, documentation, designs, and patents conceived or developed by employees within the scope of employment or using company equipment belong exclusively to AetherGrid Technologies Pvt. Ltd."),
                ("12.2 Prior Inventions Disclosure", "Newly hired personnel must declare any pre-existing personal intellectual property or active open-source maintainer roles in Schedule B prior to their start date to establish clear ownership boundaries."),
                ("12.3 Open-Source Contribution Governance", "Contributing corporate code or releasing company-built libraries under external open-source licenses (MIT, Apache-2.0, GPL) is prohibited without prior written clearance from the Architecture Review Board."),
                ("12.4 Moral Rights Waiver", "To the maximum extent permitted under Indian copyright law, employees irrevocably assign all economic rights and waive conflicting moral-right claims over commercial company deliverables."),
            ],
        },
        # Page 14
        {
            "section": "Section 13 — Data Protection & Privacy Governance",
            "title": "Data Protection Officer, Encryption Standards & Incident Reporting",
            "clauses": [
                ("13.1 Designated Data Protection Officer (DPO)", "Arjun Nair serves as the designated Data Protection Officer (DPO) of AetherGrid Technologies (contact: dpo@aethergrid.example), responsible for overseeing privacy compliance, DPIAs, and regulatory inquiries."),
                ("13.2 Data Minimization & Purpose Limitation", "Employee and customer personal data shall be collected strictly for documented operational, payroll, or contractual purposes in alignment with India's Digital Personal Data Protection (DPDP) principles."),
                ("13.3 Cryptographic Protection Standards", "All databases containing Personally Identifiable Information (PII) or customer payloads must enforce AES-256 encryption at rest and TLS 1.3 encryption in transit across public and internal networks."),
                ("13.4 Security Incident Notification SLA", "Any suspected personal data breach, credential compromise, or lost unencrypted device must be reported immediately and no later than 4 hours of discovery to the Security Operations Center (SOC) and DPO."),
            ],
        },
        # Page 15
        {
            "section": "Section 14 — Acceptable Use & Information Security Controls",
            "title": "Endpoint Security, MFA, Removable Media & Public AI Rules",
            "clauses": [
                ("14.1 Mandatory Multi-Factor Authentication", "Hardware-backed or FIDO2/TOTP Multi-Factor Authentication (MFA) is mandatory for all corporate SSO logins, cloud consoles, source repositories, and VPN gateways."),
                ("14.2 Removable Media Restriction", "USB mass storage ports on corporate laptops are disabled by technical policy. Exceptions for approved hardware debugging require a time-bound InfoSec ticket."),
                ("14.3 Public Generative AI Restriction", "Employees must never paste proprietary source code, unpublished pricing, client contracts, or personal employee data into unapproved public generative AI web tools."),
                ("14.4 Automatic Screen Lock", "All corporate workstations and laptops must enforce an automatic screen lock timeout not exceeding 5 minutes of inactivity."),
            ],
        },
        # Page 16
        {
            "section": "Section 15 — Notice Periods & Resignation Procedures",
            "title": "Standard, Probationary & Senior Leadership Notice Terms",
            "clauses": [
                ("15.1 Confirmed Full-Time Employee Notice Period", "A confirmed full-time employee in Grades L1 through L6 must provide a minimum written notice period of 60 calendar days prior to their intended last working day."),
                ("15.2 Probationary Employee Notice Period", "During the active 90-day probationary period, either the employee or AetherGrid may terminate employment by providing 15 calendar days written notice or base salary in lieu thereof."),
                ("15.3 Senior Leadership Notice Period", "Senior leadership personnel in Grades L7 through L9 must provide a minimum notice period of 90 calendar days to ensure orderly executive and client transition."),
                ("15.4 Notice Period Buyout & Garden Leave", "Notice period shortfall buyouts are not an automatic right and require joint written approval from the Business Unit Head and VP People Operations. AetherGrid reserves the right to place resigning staff on paid garden leave."),
            ],
        },
        # Page 17
        {
            "section": "Section 16 — Termination for Cause & Without Cause",
            "title": "Summary Dismissal Grounds, Severance & Notice-in-Lieu",
            "clauses": [
                ("16.1 Termination for Cause", "AetherGrid may terminate employment immediately without notice or severance pay for gross misconduct, financial fraud, deliberate breach of confidentiality, falsification of records, or substantiated workplace harassment."),
                ("16.2 Termination Without Cause", "For organizational restructuring or role redundancy, AetherGrid may terminate a confirmed employee without cause by serving 60 calendar days written notice or paying 60 days base salary in lieu of notice."),
                ("16.3 Vendor Contract Termination for Convenience", "AetherGrid may terminate an active vendor Master Services Agreement for convenience by delivering 30 calendar days prior written notice and paying for accepted milestones completed up to the termination date."),
                ("16.4 Cure Period for Material Breach", "Where a remediable material breach occurs under a commercial supplier agreement, the non-breaching party must issue written notice granting a 15 business day cure period prior to termination."),
            ],
        },
        # Page 18
        {
            "section": "Section 17 — Exit Clearance & Post-Termination Obligations",
            "title": "Asset Return, Full & Final Settlement & Non-Solicitation",
            "clauses": [
                ("17.1 Corporate Asset Return", "Departing employees must return all company laptops, monitors, security keys, corporate credit cards, and physical files on or before 5:00 PM IST on their final working day."),
                ("17.2 Full and Final (FnF) Settlement Timeline", "Upon completion of IT, Finance, and Manager exit clearance forms, AetherGrid processes Full and Final settlement—including earned salary, approved expenses, and eligible leave encashment—within 30 calendar days of separation."),
                ("17.3 Post-Termination Non-Solicitation", "For 12 months following separation, former employees and contractors shall not directly or indirectly solicit AetherGrid clients or induce current employees to leave the company."),
                ("17.4 Reference & Experience Letters", "Relieving letters and service certificates are issued electronically within 7 business days after Full and Final settlement clearance."),
            ],
        },
        # Page 19
        {
            "section": "Section 18 — Limitation of Liability & Indemnification",
            "title": "Aggregate Liability Cap, Carve-Outs & Employee Liability",
            "clauses": [
                ("18.1 Commercial Aggregate Liability Cap", "Except for uncapped carve-outs, AetherGrid's aggregate cumulative liability under any standard client services agreement is capped at the total fees actually paid by the client in the preceding 12 months."),
                ("18.2 Exclusion of Consequential Damages", "Neither party shall be liable to the other for indirect, incidental, special, punitive, or consequential damages, including lost profits or loss of business goodwill."),
                ("18.3 Uncapped Liability Carve-Outs", "Liability caps do not apply to third-party intellectual property infringement indemnities, intentional breach of confidentiality obligations, or willful misconduct."),
                ("18.4 Employee Personal Liability Boundary", "Employees acting in good faith within authorized duties are indemnified by the company; personal financial liability applies only in cases of willful misconduct, fraud, gross negligence, or intentional data theft."),
            ],
        },
        # Page 20
        {
            "section": "Section 19 — Insurance, Force Majeure & Risk Allocation",
            "title": "Cyber Coverage, Force Majeure Notice & Extended Suspension",
            "clauses": [
                ("19.1 Corporate Cyber Liability Insurance", "AetherGrid maintains commercial Cyber & Technology Errors & Omissions insurance with an aggregate policy limit of INR 15 Crore, renewed annually."),
                ("19.2 Force Majeure Excuse of Performance", "Neither party is liable for delay or failure caused by Force Majeure events (natural disasters, war, government lockdowns, or regional grid failures), provided written notice is sent within 5 business days of occurrence."),
                ("19.3 Extended Force Majeure Termination Right", "If a qualifying Force Majeure event continues uninterrupted for more than 60 consecutive calendar days, either contracting party may terminate the affected Statement of Work without penalty."),
                ("19.4 Subprocessor Risk Flow-Down", "Vendors engaging authorized subprocessors remain fully liable for the acts, omissions, and security breaches of their subprocessors as if performed by the vendor directly."),
            ],
        },
        # Page 21
        {
            "section": "Section 20 — Disciplinary Procedures & POSH Governance",
            "title": "Progressive Discipline Tiers & Internal Complaints Committee",
            "clauses": [
                ("20.1 Progressive Disciplinary Framework", "Non-critical policy infractions follow four progressive stages: (1) Documented verbal counseling, (2) First written warning valid for 6 months, (3) Final written warning with a 30-to-60-day Performance Improvement Plan (PIP), and (4) Termination."),
                ("20.2 Right of Employee Response", "An employee receiving a formal written warning or PIP has 5 business days to submit a written explanation or supporting evidence to People Operations for the personnel record."),
                ("20.3 Prevention of Sexual Harassment (POSH)", "AetherGrid enforces zero tolerance toward workplace harassment. Complaints are investigated confidentially by the statutory Internal Complaints Committee (ICC) and resolved within 90 calendar days."),
                ("20.4 Administrative Suspension During Investigation", "During serious misconduct or fraud investigations, an employee may be placed on paid administrative suspension for up to 21 calendar days while evidence is audited."),
            ],
        },
        # Page 22
        {
            "section": "Section 21 — Dispute Resolution & Governing Law",
            "title": "Internal Escalation, Arbitration Seat & Governing Jurisdiction",
            "clauses": [
                ("21.1 Good-Faith Internal Escalation", "Before initiating external proceedings, employment or commercial disputes must be escalated in writing to the VP People Operations and General Counsel, who shall confer within 15 business days."),
                ("21.2 Arbitration Clause", "Unresolved commercial contract disputes shall be referred to final and binding arbitration by a sole arbitrator appointed under the Arbitration and Conciliation Act, 1996."),
                ("21.3 Seat, Venue & Language", "The legal seat and venue of arbitration is Bengaluru, Karnataka, India, and all arbitral proceedings and pleadings shall be conducted in English."),
                ("21.4 Governing Law", "This handbook and all standard agreements referencing it are governed by and construed in accordance with the laws of the Republic of India, with exclusive court jurisdiction in Bengaluru."),
            ],
        },
        # Page 23
        {
            "section": "Section 22 — Contract Obligations, Subcontracting & Amendments",
            "title": "Assignment Limits, Written Amendments & Compliance Attestation",
            "clauses": [
                ("22.1 Prohibition on Unauthorized Subcontracting", "No contractor or vendor may assign contract rights or subcontract deliverables to third parties without prior written authorization signed by AetherGrid's Procurement and Legal leads."),
                ("22.2 Written Amendment Requirement", "No waiver, modification, or verbal representation alters a signed agreement unless executed as a written amendment signed by authorized signatories of both parties."),
                ("22.3 Annual Compliance Attestation", "All employees and active managed-service vendors must complete the annual Policy & Anti-Bribery Compliance Attestation no later than 31 March each year."),
                ("22.4 Audit Inspection Rights", "For enterprise data-processing contracts, AetherGrid reserves the right to conduct one compliance audit per year upon 15 business days advance written notice."),
            ],
        },
        # Page 24
        {
            "section": "Section 23 — Anti-Bribery, Gifts & Conflict of Interest",
            "title": "Zero-Tolerance Integrity, Gift Thresholds & Outside Work",
            "clauses": [
                ("23.1 Anti-Bribery & Anti-Corruption", "AetherGrid maintains zero tolerance for bribery, kickbacks, or facilitation payments to public officials or private commercial counterparties anywhere in the world."),
                ("23.2 Corporate Gift Value Cap", "Employees may not accept gifts, hospitality, or entertainment from vendors or clients exceeding INR 2,500 in fair market value; higher-value items must be politely declined or surrendered to Compliance."),
                ("23.3 Outside Employment & Moonlighting", "Full-time employees may not engage in concurrent paid employment, competing advisory roles, or commercial freelancing without prior written conflict-of-interest clearance from People Operations."),
                ("23.4 Related-Party Vendor Disclosure", "Any employee involved in procurement must immediately disclose personal or familial financial interests in a prospective vendor prior to bid evaluation."),
            ],
        },
        # Page 25
        {
            "section": "Section 24 — Business Continuity & Disaster Recovery",
            "title": "Service Recovery Objectives, DR Drills & On-Call Readiness",
            "clauses": [
                ("24.1 Recovery Time & Point Objectives", "Tier-1 production cloud platforms must maintain a Recovery Time Objective (RTO) of 4 hours and a Recovery Point Objective (RPO) of 1 hour under documented disaster recovery runbooks."),
                ("24.2 Quarterly Disaster Recovery Drills", "Infrastructure and SRE teams must execute and document failover disaster recovery drills once every calendar quarter under the supervision of Siddharth Menon (Head of IT Infrastructure)."),
                ("24.3 Priority-1 Incident Standby", "Designated critical-operations engineers on weekly on-call rotation must acknowledge Severity-1 (P1) production alerts within 15 minutes and receive compensatory time off for weekend incident response."),
                ("24.4 Backup Immutability", "Production database snapshots must be replicated to an isolated secondary geographic region with immutable object lock retained for 35 days."),
            ],
        },
        # Page 26
        {
            "section": "Section 25 — Mandatory Training & Onboarding Compliance",
            "title": "Compliance Training Deadlines & Bonus Eligibility Gate",
            "clauses": [
                ("25.1 30-Day Onboarding Training Window", "New hires must complete mandatory courses in Information Security, Data Privacy, POSH Awareness, and Code of Ethics within 30 calendar days of joining."),
                ("25.2 Annual Compliance Refresher", "All active employees must complete annual compliance refresher modules within 45 days of assignment by the Learning Management System."),
                ("25.3 Variable Bonus Eligibility Gate", "Failure to complete assigned mandatory compliance trainings by the fiscal year cutoff date (31 March) automatically freezes eligibility for the annual variable performance bonus."),
                ("25.4 Role-Specific Secure Coding Training", "Software engineers with repository commit privileges must complete OWASP Secure Coding certification every 12 months."),
            ],
        },
        # Page 27
        {
            "section": "Section 26 — Seasonal Exceptions & Legacy Transitional Clauses",
            "title": "Q4 Freeze Overrides & Legacy Tier-B Contractor Payment Exception",
            "clauses": [
                ("26.1 Q4 Peak Release Leave Restriction", "Notwithstanding standard Privilege Leave rules in Section 4, during the Q4 Peak Release Freeze (15 November to 31 December), engineering personnel require additional written VP approval for leave exceeding 3 consecutive working days."),
                ("26.2 Legacy Tier-B Contractor Payment Exception", "CONFLICT NOTE: While Section 7.1 mandates Net 30 calendar days for standard vendor invoices, legacy Tier-B individual contractors onboarded prior to 1 January 2023 remain governed by transitional Net 45 payment schedules unless migrated to the v4.2 Master Agreement."),
                ("26.3 Client-Site Hybrid Override", "Employees assigned to dedicated client premises may be required to follow the client's 5-day on-site attendance schedule rather than AetherGrid's standard 3-day hybrid policy in Section 10.1."),
                ("26.4 Ambiguity Resolution Protocol", "Where an operational exception in Section 26 appears to conflict with a general policy provision, employees must escalate the discrepancy to People Operations or Compliance Governance for written confirmation before acting."),
            ],
        },
        # Page 28
        {
            "section": "Section 27 — Whistleblower & Non-Retaliation Protection",
            "title": "Anonymous Reporting Channel, Investigation SLA & Safeguards",
            "clauses": [
                ("27.1 Ethics & Whistleblower Hotline", "Employees, contractors, and vendors may report suspected financial fraud, policy violations, or safety hazards anonymously via the 24x7 Ethics Hotline or compliance@aethergrid.example."),
                ("27.2 Non-Retaliation Guarantee", "AetherGrid strictly prohibits retaliation, demotion, harassment, or adverse employment action against any individual who raises a compliance concern in good faith."),
                ("27.3 Chief Compliance Officer Review SLA", "Chief Compliance Officer Kavya Subramanian acknowledges and initiates preliminary assessment of all whistleblower disclosures within 7 business days of submission."),
                ("27.4 Malicious False Reporting", "While good-faith reports are fully protected even if unsubstantiated, knowingly fabricating false allegations with malicious intent constitutes a disciplinary offense."),
            ],
        },
        # Page 29
        {
            "section": "Section 28 — Record Retention & Audit Trail Governance",
            "title": "Retention Periods, Immutable Logs & Legal Hold Overrides",
            "clauses": [
                ("28.1 Seven-Year Retention Standard", "Signed employment contracts, payroll registers, vendor MSAs, tax filings, and disciplinary records are retained securely for a minimum of 7 years following contract expiry or employee separation."),
                ("28.2 Immutable Audit Logs", "Access logs for production systems, financial approvals, and compliance policy acknowledgments must be stored in tamper-evident append-only storage."),
                ("28.3 Legal Hold Override", "Upon issuance of a formal Legal Hold notice by General Counsel due to pending litigation or regulatory inquiry, all scheduled automated deletion of covered records is immediately suspended."),
                ("28.4 Secure Media Disposal", "Decommissioned hard drives and physical confidential documents must undergo cryptographic erasure or cross-cut shredding certified by IT Asset Management."),
            ],
        },
        # Page 30
        {
            "section": "Section 29 — Key Definitions, Quick Reference & Policy Sign-Off",
            "title": "Standard Definitions, Threshold Summary & Executive Approval",
            "clauses": [
                ("29.1 Key Definitions", "'Business Day' means Monday through Friday excluding declared Karnataka public holidays. 'Gross Misconduct' means theft, fraud, violence, deliberate data exfiltration, or severe harassment."),
                ("29.2 Summary of Key Numeric Thresholds", "Workweek: 40 hours | Annual Paid Privilege Leave: 24 days | Sick Leave: 12 days | Casual Leave: 6 days | Notice Period (Confirmed L1-L6): 60 days | Standard Vendor Payment: Net 30 (Legacy Tier-B: Net 45) | Confidentiality Survival: 5 years | Aggregate Liability Cap: 12 months fees."),
                ("29.3 Periodic Policy Review Cycle", "This handbook is reviewed semi-annually by People Operations, Finance (Meera Kulkarni, VP Finance), Information Security, and Compliance Governance."),
                ("29.4 Executive Sign-Off", "Approved and issued by Rohan Deshmukh (VP People Operations) and Kavya Subramanian (Chief Compliance Officer), AetherGrid Technologies Pvt. Ltd., Bengaluru. This synthetic document contains no real personal or confidential corporate data."),
            ],
        },
    ]


def ensure_sample_policy_pdf() -> Path:
    """Create the 30-page synthetic IT policy PDF if not already present."""
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    if SAMPLE_PDF_PATH.exists() and SAMPLE_PDF_PATH.stat().st_size > 10000:
        return SAMPLE_PDF_PATH

    styles = getSampleStyleSheet()
    header_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10,
        textColor=colors.HexColor("#4F46E5"),
        spaceAfter=4,
    )
    title_style = ParagraphStyle(
        "PageTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=12,
        leading=19,
    )
    clause_title_style = ParagraphStyle(
        "ClauseTitle",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=colors.HexColor("#1E293B"),
        spaceBefore=8,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "ClauseBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        textColor=colors.HexColor("#334155"),
        leading=15,
        spaceAfter=8,
    )
    footer_style = ParagraphStyle(
        "FooterNote",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        textColor=colors.HexColor("#64748B"),
        spaceBefore=14,
    )

    pages = _build_pages_content()
    story = []
    for idx, page in enumerate(pages, start=1):
        story.append(Paragraph(f"AETHERGRID TECHNOLOGIES PVT. LTD. | {page['section']}", header_style))
        story.append(Paragraph(page["title"], title_style))
        story.append(Spacer(1, 4))

        for c_title, c_body in page["clauses"]:
            story.append(Paragraph(c_title, clause_title_style))
            story.append(Paragraph(c_body, body_style))

        if idx == 30:
            table_data = [
                ["Policy Area", "Rule / Threshold", "Reference"],
                ["Annual Paid Privilege Leave", "24 days/year (2 days/month), max 10 carry-forward", "Sec 4.1, 4.3"],
                ["Notice Period", "60 days (L1-L6), 15 days (Probation), 90 days (L7+)", "Sec 15.1-15.3"],
                ["Vendor Payment", "Net 30 days standard; Net 45 legacy Tier-B", "Sec 7.1, 26.2"],
                ["Data Protection Officer", "Arjun Nair (dpo@aethergrid.example)", "Sec 13.1"],
                ["Liability Cap", "12 months fees paid; consequential damages excluded", "Sec 18.1-18.2"],
            ]
            tbl = Table(table_data, colWidths=[48 * mm, 82 * mm, 32 * mm])
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E1B4B")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(Spacer(1, 6))
            story.append(tbl)

        story.append(
            Paragraph(
                f"Page {idx} of 30 — Synthetic Policy Document for PolicyPilot Academic Demonstration (Non-Legal-Advice Reference)",
                footer_style,
            )
        )
        if idx < len(pages):
            story.append(PageBreak())

    doc = SimpleDocTemplate(
        str(SAMPLE_PDF_PATH),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="AetherGrid Technologies Employee Policy & Compliance Handbook v4.2",
        author="PolicyPilot Synthetic Generator",
    )
    doc.build(story)
    return SAMPLE_PDF_PATH

