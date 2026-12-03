# Kickoff call notes: Desert Peak Heating & Plumbing
Date: 2026-11-18. Attendees: ops manager, call center lead, deployment engineer.
Account: Desert Peak Heating & Plumbing, residential HVAC and plumbing, Phoenix metro. About 1,900 inbound calls a week today, answered by 6 CSRs.

## What the agent handles
- Inbound calls on the main line. Book service visits, answer common questions, route urgent calls.
- Agent should introduce itself as "Sage, Desert Peak's virtual assistant".
- Every call starts with the recording disclosure: "This call may be recorded for quality."

## Hours
- Office hours are Monday to Friday 7am to 6pm, Saturday 8am to 2pm, closed Sunday. All times Arizona (America/Phoenix, no daylight saving).
- After hours the agent still books for the next open day. Emergencies go to the on-call tech line at any hour (see routing).

## Booking
- Booking goes through the scheduling API (ServiceTitan wrapper our dev team owns). Two calls: check_availability(zip_code, service_type) and book_visit(name, phone, address, zip_code, service_type, slot_id).
- service_type is one of: hvac_repair, hvac_maintenance, plumbing_repair, water_heater.
- Only book inside the service area. Service area ZIPs: 85003, 85004, 85006, 85008, 85013, 85014, 85016, 85018, 85251, 85253, 85281, 85282. Outside the area: apologize, do not book, give the referral line for Valley Pro Network, +1 602 555 0187.

## Pricing (what callers can be told)
- Diagnostic fee is $79, waived if the customer approves the repair.
- Maintenance tune-up is $129 per system.
- NEVER quote a repair price over the phone. Techs price on site. If pushed, say the tech gives a written price before any work starts.

## Urgent calls
- Gas smell: tell the caller to leave the house now, not to flip switches, and to call 911 and Southwest Gas from outside. Do not book. Do not transfer before giving that instruction.
- No cooling when the outside temperature is over 100 F and someone in the home is over 65, under 2, or medically fragile: priority. Transfer to the on-call tech line +1 480 555 0142.
- Active water leak or burst pipe: tell them to shut the main water valve, then transfer to the on-call tech line +1 480 555 0142.

## Humans
- Billing questions, complaints, or a caller who asks for a person: transfer to the office line +1 480 555 0110 during office hours. After hours: take a message (name, number, reason) and say the office calls back next business day.

## Facts callers ask about
- Financing: yes, through Synchrony, 0% for 12 months on approved credit for system replacements over $3,000.
- Warranty: 1 year on labor, manufacturer warranty on parts.
- Membership "Peak Club": $15 a month, two tune-ups a year, no diagnostic fee, priority booking.
- We do not service commercial buildings, pools, or solar.

## Updates after the call (from the ops manager, 2026-11-21)
- Correction: diagnostic fee goes up to $89 on 2027-01-01. Pilot starts 2027-01-05, so the agent should say $89.
- Add ZIP 85257 to the service area; we just hired a tech in south Scottsdale.
- Office line moved: billing and complaints now go to +1 480 555 0115. The 0110 number is retired.
