from pathlib import Path
import csv
from docx import Document
from app.config import DATA_DIR

# Synthetic training/demo content only. Replace or extend with trusted public documents.
DOCS = [
("account_password.txt","Account Access","Password Reset","Employees can reset a forgotten password from the company account portal. Select Forgot Password, verify identity using the registered email or authenticator, and create a strong unique password. IT will never ask users to share their password. If the registered recovery method is unavailable, contact the service desk and provide your employee ticket number."),
("account_mfa.txt","Account Access","Multi-Factor Authentication","Multi-factor authentication (MFA) adds a second verification step after a password. Use the approved authenticator app or hardware security key. Never approve an MFA prompt you did not initiate. If repeated unexpected prompts appear, deny them and report the event to the security team immediately."),
("account_lockout.txt","Account Access","Account Lockout","After five consecutive incorrect password attempts, the demonstration account is temporarily locked for 15 minutes. Wait for the lock period to end, then retry once with the correct password. If the account remains locked, contact the service desk. Do not ask another employee to sign in using your account."),
("account_access.txt","Account Access","Access Requests","Employees request access through the IT service portal. The request must identify the business application, required role, business justification, and manager approver. Access is granted only after approval by the application owner. Emergency access must be documented and reviewed on the next business day."),
("account_offboarding.txt","Account Access","Employee Offboarding","Managers must notify IT when an employee leaves. IT disables accounts according to the approved offboarding checklist and transfers business-owned files to an authorized owner. Personal passwords must not be requested or transferred. The account owner and manager are responsible for confirming required data retention."),
("network_wifi.txt","Network","Office Wi-Fi","Connect to the staff wireless network using your assigned credentials and approved device certificate where required. Do not connect company devices to unknown open wireless networks. Guests should use the guest network and must not receive staff network credentials."),
("network_vpn.txt","Network","VPN Setup","Install the organization-approved VPN client from the software portal. Sign in with your company account and complete MFA. Choose the nearest approved gateway. If connection fails, record the displayed error and contact IT. Do not install VPN software from third-party download sites."),
("network_dns.txt","Network","DNS Troubleshooting","If websites fail to resolve by name but network connectivity is available, check the configured DNS server and reconnect to the approved network. On managed Windows devices, IT may instruct users to run ipconfig /flushdns. Do not change corporate DNS settings without authorization."),
("network_slow.txt","Network","Slow Internet","For slow connectivity, test more than one approved website, check whether colleagues are affected, and note the time and network location. Restart the approved network adapter only if permitted. Report persistent issues with test results; do not reset shared network equipment."),
("network_incident.txt","Network","Network Outage Reporting","Report suspected network outages through the service portal or the service desk phone line. Include affected building or floor, wired or wireless connection, start time, and business impact. The network team posts updates on the service status page."),
("security_phishing.txt","Security","Phishing Emails","Do not click links or open attachments in suspicious emails. Use the email client’s Report Phishing function. Do not forward suspicious content to colleagues. If credentials were entered, immediately contact the security team and change the password using the official portal."),
("security_device.txt","Security","Lost Device","Report a lost or stolen company device to the service desk and security team immediately. Provide the device asset tag, last known location, and time last seen if available. IT may remotely lock or wipe the device under the approved incident process."),
("security_data.txt","Security","Data Classification","Public information may be shared externally. Internal information is for approved business use. Confidential and restricted information must only be accessed and shared with explicitly authorized recipients using approved systems. When unsure, treat information as confidential and ask the data owner."),
("security_incident.txt","Security","Security Incident Response","Report suspected malware, unauthorized access, data exposure, or unusual account activity immediately using the security incident channel. Preserve relevant messages and timestamps. Do not investigate beyond your authorization, delete evidence, or contact an suspected attacker."),
("security_password.txt","Security","Password Standards","Use a unique password or passphrase for each work account and store it only in the approved password manager. Never share passwords through email, chat, or phone. Enable MFA wherever available. Report suspected credential compromise immediately."),
("hardware_laptop.txt","Hardware","Laptop Request","New or replacement laptop requests must be submitted through the IT service portal with manager approval, job role, required software, and business justification. IT selects a supported model based on role and stock availability. Users must not purchase equipment and seek reimbursement without prior approval."),
("hardware_repair.txt","Hardware","Laptop Repair","Create a hardware support ticket describing the fault, device asset tag, and troubleshooting already attempted. Back up business files to approved storage before handing over a device where possible. Do not open the laptop chassis or attempt unauthorized repairs."),
("hardware_printer.txt","Hardware","Printer Troubleshooting","Check printer power, paper supply, displayed error, and whether the correct approved printer is selected. Clear only accessible paper jams following the device instructions. Do not disassemble the printer. Include the printer location and asset label in a support ticket."),
("hardware_backup.txt","Hardware","Device Backup","Store business files in the organization-approved cloud or network storage location so they are included in managed backup. Local desktop files may not be backed up. Confirm synchronization status before replacing or returning a device."),
("hardware_asset.txt","Hardware","Asset Management","Company hardware is assigned to an employee and recorded by asset tag. Employees must protect assigned equipment, report damage or loss, and return devices during role changes or offboarding. Asset transfers require an approved service request."),
("software_install.txt","Software","Software Installation","Install approved applications from the company software portal. Applications outside the approved catalog require a software request, business justification, license review, and security approval. Users must not bypass endpoint controls or use unlicensed software."),
("software_update.txt","Software","Software Updates","Apply operating system and application updates according to IT notifications. Restart when prompted within the stated maintenance window. Do not disable endpoint protection or postpone critical security updates without an approved exception."),
("software_email.txt","Software","Email Troubleshooting","If email is not syncing, confirm network access, check the service status page, and restart the approved email client. Do not send passwords or sensitive diagnostic data in an email. Report the error text, device type, and time to the service desk."),
("software_license.txt","Software","Software Licenses","Software licenses are assigned to named users or approved devices according to contract terms. Submit a license request with the application name and business need. Do not share license keys or install a licensed application on unapproved devices."),
("hr_remote.txt","HR Policies","Remote Work Technology","Remote workers must use managed devices, approved VPN access, MFA, and approved storage. Public Wi-Fi should be avoided; if unavoidable, connect through the approved VPN. Report lost devices and suspected security incidents immediately."),
("hr_support.txt","HR Policies","IT Support Hours","The demonstration service desk operates Monday to Friday, 9:00 AM to 5:00 PM local time, excluding published public holidays. Critical security incidents should be reported immediately through the security incident channel, regardless of normal service desk hours."),
("hr_equipment.txt","HR Policies","Equipment Return","Employees leaving the organization must return assigned laptops, chargers, access cards, and other IT assets by the date coordinated with their manager and IT. IT records returned items against the asset register."),
("hr_privacy.txt","HR Policies","Employee Data Privacy","Support staff should access employee information only when necessary to resolve an approved ticket. Access must be limited to the minimum required. Sensitive employee data must not be copied into personal storage or shared with unauthorized parties."),
("hr_ticket.txt","HR Policies","Support Ticket Priority","Tickets should include a concise summary, affected service, business impact, urgency, device or application details, and relevant error messages. Do not include passwords, authentication codes, or unnecessary personal data in ticket descriptions.")
]

def main():
    for sub in ["txt", "pdf", "docx"]:
        (DATA_DIR / sub).mkdir(parents=True, exist_ok=True)
    metadata = []
    for i, (filename, category, title, body) in enumerate(DOCS, start=1):
        ext = Path(filename).suffix
        # Distribute across TXT, PDF and DOCX formats.
        fmt = ["txt", "pdf", "docx"][(i-1) % 3]
        out_name = Path(filename).stem + "." + fmt
        content = f"{title}\n\n{body}\n"
        target = DATA_DIR / fmt / out_name
        if fmt == "txt":
            target.write_text(content, encoding="utf-8")
        elif fmt == "docx":
            doc = Document()
            doc.add_heading(title, 0)
            doc.add_paragraph(body)
            doc.save(target)
        else:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            styles = getSampleStyleSheet()
            pdf = SimpleDocTemplate(str(target), pagesize=letter)
            pdf.build([Paragraph(title, styles["Title"]), Spacer(1, 12), Paragraph(body, styles["BodyText"])])
        metadata.append({
            "source": out_name, "category": category, "version": "1.0",
            "effective_date": "2026-01-01", "access_roles": "employee,it_admin,security"
        })
    with (DATA_DIR / "metadata.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=metadata[0].keys())
        writer.writeheader()
        writer.writerows(metadata)
    print(f"Created {len(DOCS)} synthetic IT support documents in {DATA_DIR}")

if __name__ == "__main__":
    main()
