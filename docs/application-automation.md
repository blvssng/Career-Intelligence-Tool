# Application Automation — Product Requirement

## Product decision

Career Intelligence should automate repetitive application preparation and tracking. The default workflow is **assisted application with explicit candidate approval**, not blind bulk submission.

## User workflow

1. Discover a vacancy and assess skills, seniority and location eligibility.
2. Build a tailored application pack from the candidate's verified profile: selected CV version, cover letter draft and proposed screening answers.
3. Show a review screen with employer, role, application destination, CV, cover letter, answers, declarations and any missing information.
4. Require the candidate to approve each application before submission.
5. Submit automatically only where the employer or ATS provides an official candidate-facing route that explicitly permits it and the candidate has authorised that individual submission.
6. Otherwise open the original application page with the prepared documents and details ready for the candidate to complete and submit.
7. Record the application as submitted only after receiving a reliable confirmation; otherwise retain a status such as prepared or awaiting submission.

## What may be automated

- Finding and ranking vacancies.
- Checking the vacancy against the candidate's profile and location eligibility.
- Selecting a relevant CV version and drafting a tailored cover letter.
- Preparing factual responses to screening questions from information the candidate has supplied.
- Reminders, follow-ups and application tracking.
- Form prefill where the destination permits it and the candidate can review the information.

## What must remain under candidate control

- Final approval for every application.
- Work-authorisation, visa, legal declarations, conflict-of-interest and demographic questions.
- Salary expectations and availability unless explicitly provided by the candidate.
- Any question where the candidate's truthful answer is not already known.
- Final submission where the employer's site does not provide an authorised automated route.

Never invent qualifications, skills, experience, references, certifications or answers. Do not submit bulk applications without separate approval for each role.

## Platform and ATS restrictions

- Do not use unauthorised bots or browser automation to submit applications on LinkedIn or Indeed. Indeed's terms prohibit third-party automation of Indeed Apply outside its official vendors and tools. LinkedIn's terms prohibit unauthorised automated means for accessing or extracting data from LinkedIn; platform rules and account safety must be respected.
- Employer ATS APIs are not automatically available to candidates. Greenhouse's Job Board API documentation describes application submission using an employer-side API key. A public job listing or job-board feed does not grant a jobseeker permission to use that endpoint.
- For each application destination, check current terms and whether a candidate-facing submission integration is actually available.

## Implementation phases

### MVP
- Application pack preparation.
- Human review and approval.
- Open original application URL.
- Manual confirmation and tracker update.

### Later enhancement
- Official integrations for destinations that explicitly permit candidate submission.
- Browser-assisted prefill only where permitted, with the user reviewing every field.
- Confirmation capture and robust error handling.

## Privacy and security

Candidate CVs and profiles are sensitive personal data. Keep them out of public GitHub files, test fixtures, logs and screenshots. Do not store job-board passwords. Store any integration credentials as private environment secrets. Provide candidate data export and deletion controls before inviting external users.
