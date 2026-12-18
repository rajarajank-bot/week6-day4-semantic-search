import os
from fpdf import FPDF
from docx import Document

os.makedirs("data", exist_ok=True)
docs_content = [
    ("leave_policy.pdf", "pdf", "Leave and Attendance Policy",
     "Full-time employees receive 12 casual leaves and 12 earned leaves annually. Sick leave over 2 days requires a medical certificate. Maternity leave is 26 weeks and paternity leave is 10 working days."),
    ("wfh_policy.pdf", "pdf", "Work From Home Policy",
     "Eligible employees may work remotely up to 2 days per week with manager approval. Extended remote work over 2 weeks needs HR sign-off. Core hours are 10 AM to 4 PM IST."),
    ("it_security.pdf", "pdf", "IT Security Policy",
     "Passwords must be at least 12 characters and reset every 90 days. Two-factor authentication (2FA) is mandatory for email, cloud, and VPN logins."),
    ("vpn_manual.pdf", "pdf", "VPN Access Manual",
     "Use Cisco AnyConnect VPN before accessing internal staging or production servers. Report any suspicious phishing emails to the IT security helpdesk immediately."),
    ("travel_policy.pdf", "pdf", "Travel and Expense Policy",
     "Pre-approve business travel 5 days in advance. Submit GST invoices and receipts within 7 days after return. Meal allowance is capped at Rs. 1500 per day for Tier-1 cities."),
    ("payroll_guide.pdf", "pdf", "Payroll and Tax Guide",
     "Salaries are credited on the last working day of each month. Provident Fund is 12 percent of basic salary. Upload tax investment proofs before January 31."),
    ("appraisal_policy.pdf", "pdf", "Performance Appraisal Policy",
     "Annual appraisals happen in April based on OKRs. Mid-year reviews happen in October. At least 20 hours of annual upskilling is required for promotion eligibility."),
    ("health_insurance.pdf", "pdf", "Health Insurance Handbook",
     "Group medical insurance covers employee, spouse, two children, and dependent parents up to Rs. 5,00,000. Cashless hospitalization is available at 8000+ hospitals."),
    ("code_of_conduct.pdf", "pdf", "Code of Conduct",
     "Maintain professionalism and integrity. Zero tolerance for harassment or discrimination. Never upload confidential client code to public GitHub repositories."),
    ("onboarding_guide.pdf", "pdf", "Employee Onboarding Guide",
     "New joiners must submit KYC documents on day one. Laptop allocation and HRMS activation are completed within 48 hours of joining."),
    ("asset_policy.pdf", "pdf", "Hardware and Software Assets",
     "Software installation requires an IT Helpdesk ticket. Pirated tools are banned. Report lost or stolen corporate laptops within 24 hours."),
    ("api_standards.pdf", "pdf", "API Engineering Standards",
     "All REST APIs must use HTTPS, return JSON responses, and enforce rate limiting. Authenticate webhooks with HMAC-SHA256 signatures."),
    ("docker_guidelines.pdf", "pdf", "Docker Deployment Guidelines",
     "Use multi-stage Dockerfiles to keep images small. Never hardcode secrets inside images; pass credentials using environment variables."),
    ("database_policy.pdf", "pdf", "Database Backup Policy",
     "Production PostgreSQL databases run automated daily snapshots at 2 AM IST with 30-day retention. Restore drills are conducted quarterly."),
    ("safety_manual.pdf", "pdf", "Office Safety Manual",
     "Visitors must register at reception and wear temporary badges. Fire evacuation drills are conducted every quarter under floor wardens."),
    ("incident_response.pdf", "pdf", "Incident Response Plan",
     "Severity-1 outages must be acknowledged within 15 minutes. Post-mortem root cause analysis documents are published within 48 hours of resolution."),
    ("empty_test.pdf", "pdf", "Empty Placeholder", ""),
    ("hr_faq.docx", "docx", "HR Frequently Asked Questions",
     "Form 16 is issued in June every year via HRMS. Bank account updates must be submitted before the 20th of the month to reflect in the same payroll."),
    ("project_workflow.docx", "docx", "Project Git Workflow",
     "Always create feature branches from main. Submit Pull Requests for peer review and ensure pytest passes with at least 80 percent coverage before merging."),
    ("release_notes.txt", "txt", "Platform Release Notes",
     "Version 2.4 introduces faster vector indexing, HMAC webhook verification, and automated SHA-256 document hash deduplication.")
]
sources_lines = ["# Document Sources\n", "| Filename | Type | Origin |\n", "| :--- | :--- | :--- |\n"]
for fname, ftype, title, body in docs_content:
    path = os.path.join("data", fname)
    if ftype == "pdf":
        pdf = FPDF()
        pdf.add_page()
        if body:
            pdf.set_font("Helvetica", "B", 15)
            pdf.cell(0, 12, title, ln=True)
            pdf.set_font("Helvetica", "", 12)
            pdf.multi_cell(0, 8, (body + "\n\n") * 2)
        pdf.output(path)
    elif ftype == "docx":
        d = Document()
        d.add_heading(title, level=1)
        d.add_paragraph(body)
        d.add_paragraph(body)
        d.save(path)
    elif ftype == "txt":
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"{title}\n\n{body}\n")
    sources_lines.append(f"| {fname} | {ftype.upper()} | Internal synthetic corporate corpus (Week 6 Day 4) |\n")
with open("sources.md", "w", encoding="utf-8") as f:
    f.writelines(sources_lines)
print(f"Generated {len(docs_content)} documents in 'data/' and created 'sources.md'.")
