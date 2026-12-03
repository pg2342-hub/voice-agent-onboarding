# Implementation kickoff: Cedar Specialty Pharmacy refill line
2026-11-20. Pharmacy operations director, compliance officer, PIC (pharmacist in charge), deployment engineer.

Cedar Specialty Pharmacy dispenses specialty medications (injectables for autoimmune conditions, oral oncology) to about 7,000 active patients. The refill line gets ~1,100 calls a week. Pilot scope: inbound refill line only. Outbound adherence calls are phase 2.

Agent name: "Rowan". Language English only for the pilot; Spanish callers get transferred to the Spanish-speaking pharmacy technician queue at +1 312 555 0164.

HIPAA. BAA signed 2026-11-14. Compliance requirements:
1. Identity verification BEFORE any patient-specific information: full name, date of birth, AND the prescription number. All three must match via verify_patient(full_name, date_of_birth, rx_number). If verification fails twice, transfer to the pharmacy technician queue +1 312 555 0160.
2. Never confirm or deny that someone is a patient before verification. Not even "I don't see you in our system".
3. If the caller is a caregiver, they still need the patient's three identifiers.
4. Call recordings and transcripts: compliance wants no stored PII in the voice platform. (Deployment note: set data storage to exclude PII.)

Refills. After verification: get_refill_status(rx_number) returns status, refills remaining, and next eligible date. request_refill(rx_number, ship_to_confirmed) places the request. Agent must confirm the shipping address on file is still correct (yes/no) before request_refill. If refills remaining is 0, do not place the request; tell the caller we will contact the prescriber, and say we will call them back within 2 business days.

Clinical questions. The agent NEVER gives medical advice, dosing guidance, or advice about side effects or interactions. It transfers to the on-duty pharmacist at +1 312 555 0150. Pharmacist line hours: Mon-Fri 8am-8pm, Sat 9am-1pm Central. Outside those hours, for clinical questions: offer a callback from the pharmacist next business day.

Emergencies: if the caller describes trouble breathing, chest pain, swelling of the face or throat, or says they took too much, tell them to call 911 right away (or Poison Control 1-800-222-1222 for an overdose without those symptoms). Do not transfer to the pharmacist first.

Pharmacy hours (for the "when are you open" question): Monday-Friday 8:00-20:00, Saturday 9:00-13:00, closed Sunday. America/Chicago.

FAQ the director wants covered:
- Shipping is free, overnight, cold-chain packed for refrigerated medications. Orders placed by 2pm Central ship the same day.
- Copay assistance: the patient support team enrolls eligible patients in manufacturer copay programs; transfer to the technician queue for enrollment.
- Sharps containers: free with every injectable shipment on request.

PIC follow-up email 2026-11-24: Saturday hours change to 9:00-12:00 starting with the pilot, for both the pharmacy and the pharmacist line. Also, the technician queue moved to +1 312 555 0161 (0160 now rings a fax).
