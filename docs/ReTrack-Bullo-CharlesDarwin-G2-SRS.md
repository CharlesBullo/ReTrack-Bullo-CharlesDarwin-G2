# System Requirements Specification (SRS)

## ReTrack - Lost and Found System

**Document status:** Draft for deployment; deployment URL and public demo passwords must be filled in after Render provisioning.  
**Prepared by:** Bullo, Charles Darwin M.  
**Section:** G2  
**Course:** CSIT327 - Information Management 2  
**System version:** Final increment (source as of December 6, 2026)  
**Deployment link:** PENDING - insert the live HTTPS Render URL after successful deployment.  
**GitHub repository:** https://github.com/CharlesBullo/ReTrack-Bullo-CharlesDarwin-G2

## 1. Introduction

### 1.1 Purpose

This SRS describes the implemented ReTrack web application, its role-based workflows, security and data requirements, and deployment configuration. It is intended for users, evaluators, maintainers, and the hosting operator.

### 1.2 Scope

ReTrack is a web-based lost-and-found application for a school or organization. Members can create groups, join with a code, and report lost or found belongings. Members can browse open reports within groups they belong to, search and filter them, and remove their own report by marking it found. Admin-role users see account statistics and recent members. The system uses Django-rendered pages, PostgreSQL, and HTML/CSS.

The repository contains a Render deployment Blueprint for a free web service, production static-file serving, PostgreSQL environment configuration, and private Supabase S3-compatible media storage. The production deployment has not yet been provisioned: its HTTPS URL, database/storage credentials, and test passwords are pending operator setup. Do not treat this document as evidence of a live deployment until those fields are completed.

### 1.3 Definitions

- **Member:** A registered user with the standard member role.
- **Admin:** A registered user with the application admin role. This role grants the admin dashboard; Django site-administration privileges are separately controlled by Django staff/superuser flags.
- **Group:** A school or organization with memberships and group-scoped reports.
- **Report:** A lost or found item record, optionally associated with a group and photo.

## 2. Overall Description

### 2.1 Product perspective

ReTrack is a server-rendered Django application. PostgreSQL stores accounts, profiles, groups, memberships, categories, and reports. The Render Blueprint installs Gunicorn and WhiteNoise, collects static files, applies migrations at service startup, and uses environment variables for secrets. Supabase Storage can be configured for durable private media using signed URLs.

### 2.2 User classes

1. **Visitor:** Can register and log in; cannot view protected pages or reports.
2. **Member:** Can manage their own profile, join/create groups, and create and view reports permitted by group membership.
3. **Admin-role user:** Can view the admin dashboard. Application admin role is not automatically equivalent to Django superuser/staff access.
4. **Operator:** Configures Render, PostgreSQL, media storage, secrets, demo accounts, and sample data.

### 2.3 Operating environment

- Supported web browsers with HTML5, CSS, cookies, and HTTPS.
- Python 3.12 and Django 5.x.
- PostgreSQL database; SQLite is not a supported deployment database.
- Render web service and Supabase PostgreSQL/Storage are the configured deployment targets.

### 2.4 Constraints and assumptions

- A report can only be posted to an active group the user belongs to; a user must join a group before reporting.
- Email verification and password reset are not implemented.
- Production requires environment configuration for Django secret key, database, and Supabase media storage. Those values must never be committed.
- Render's free web service may sleep when idle. External media storage is required for photo persistence across redeployments.

## 3. Functional Requirements

### 3.1 Accounts and access

- **FR-01 Registration:** A visitor can register with username, name, email, user type, and password confirmation. New registrations receive the Member role. Email uniqueness is checked case-insensitively; an optional email-domain restriction is configurable.
- **FR-02 Authentication:** Users can log in with username and password. Successful login redirects to the role-appropriate dashboard. Logout requires POST and CSRF validation.
- **FR-03 Role authorization:** Role dashboards require login and the correct role. Unauthorized users are redirected to their own dashboard with a message. Private group/report views return 404 to non-members.
- **FR-04 Profile:** A user can view and update their own name, email, user type, school/staff ID, contact number, and profile photo. Users cannot edit their role. Profile photo upload is limited to 2 MB.

### 3.2 Groups and memberships

- **FR-05 Create group:** A logged-in user can create a school or organization group and becomes its owner.
- **FR-06 Join group:** A logged-in user can join an active group using its join code. Join codes are case-insensitive at entry.
- **FR-07 Membership rules:** A user may have only one membership per group. Only owners/moderators can manage group-level actions. The final owner cannot leave until another owner exists.
- **FR-08 Browse groups:** Members can view their active groups and open a group's detail page. Non-members cannot access private group pages.

### 3.3 Lost-and-found reports

- **FR-09 Create report:** A logged-in member can create a lost or found report with title, category, location, event date, optional description, optional photo, and one of the member's active groups. The server assigns the report kind and reporter; client-supplied values are not trusted. Users without a group are redirected to join/create one.
- **FR-10 Browse and search:** A group member can browse open reports in the group. The group page supports lost/found/all filters, text search over title, description, location, and category, and pagination of 12 records.
- **FR-11 Visibility:** Group reports are visible to members of that active group and to the reporter. Older ungrouped public reports are visible to logged-in users.
- **FR-12 Mark found:** Only the report's creator can mark their report found. The current implementation permanently deletes the report and its local image rather than retaining a returned-status history.
- **FR-13 Dashboard:** The member dashboard shows group tiles and the user's latest reports with total/open counts. The admin dashboard shows member counts, members added in the last 30 days, admin count, and up to eight recent members.

### 3.4 Errors and feedback

- **FR-14 User feedback:** Successful and invalid actions display Django messages and form errors.
- **FR-15 Not found:** With `DEBUG=False`, invalid URLs and inaccessible object IDs use the custom `templates/404.html` page rather than Django's debug page.

## 4. Non-Functional Requirements

### 4.1 Security

- Passwords are stored using Django's password hashing and password validators.
- Forms use Django validation; database access uses the ORM and model constraints.
- Protected views enforce login, role, ownership, and membership checks on the server.
- State-changing logout and membership/report actions use POST and CSRF protection.
- Production sets `DEBUG=False`, requires an environment-provided `DJANGO_SECRET_KEY`, enables HTTPS redirection and secure session/CSRF cookies, and trusts the Render proxy HTTPS header.
- `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` include the Render service hostname automatically; extra hosts/origins can be configured through environment variables.
- Private Supabase media uses S3-compatible signed URLs. Production refuses to start until its bucket and access credentials are configured.

### 4.2 Performance and availability

- Frequently accessed related records are loaded with `select_related` and aggregate dashboard totals use database aggregation.
- Static assets are collected during the Render build and served with WhiteNoise compression/manifest storage.
- The service uses Gunicorn rather than Django's development server. Free-tier sleep/wake latency is an expected hosting limitation.

### 4.3 Data integrity

- Unique constraints protect category names, group names/slugs/join codes, and group membership pairs.
- Foreign-key deletion behavior protects referenced categories and groups, and account deletion cascades to associated records where configured.
- Multi-step group creation and owner membership creation use a database transaction.

## 5. Data Requirements

The main entities are Django users, user profiles, organizations, memberships, item categories, and item reports. A report belongs to one reporter and category, and may belong to one organization. Organizations have multiple memberships and reports. Profile records have a one-to-one relationship with users. Database migrations are included and are applied by the Render service startup command.

## 6. Deployment and Operation

1. Deploy the `main` branch using the repository's `render.yaml` Blueprint.
2. Configure PostgreSQL connection variables in Render; use TLS/SSL mode required by the provider.
3. Create a private Supabase Storage bucket, enable S3 credentials, and configure the four `SUPABASE_*` variables in Render.
4. Keep `DJANGO_DEBUG=false`; use Render's generated `DJANGO_SECRET_KEY`. Set `DEMO_ADMIN_PASSWORD` and `DEMO_MEMBER_PASSWORD` to test-only passwords (minimum 12 characters).
5. The build runs `collectstatic`; service startup applies migrations and creates demo accounts, a demo school group, memberships, and lost/found sample reports when both demo passwords are present.
6. Verify the public HTTPS URL in a private browser window, including login, report creation/browsing, group privacy, static files, photos, and the custom 404 page.

**Live deployment URL:** PENDING Render provisioning.  
**Test account usernames:** `demo-admin` (Admin), `demo-member` (Member).  
**Test passwords:** Set in Render as `DEMO_ADMIN_PASSWORD` and `DEMO_MEMBER_PASSWORD`; publish only those test-only values in the repository README after provisioning.

## 7. Verification

The repository includes Django tests for registration, authentication, role isolation, report creation, membership restrictions, group privacy, report visibility, search/filtering, and marking reports found. Django's production-mode system check and static collection should be run after configuring the production environment. Full hosted acceptance testing remains pending until Render and the hosted database/storage credentials are configured.

## 8. Future Work / Not Implemented

- Password reset and email verification.
- Automatic lost/found matching, notifications, and in-app messaging.
- Custom 500 error page and audit/history for reports marked found.
- Date-in-the-future validation and a dedicated item-photo size/type validation policy.
- Staff tooling for moderation and content review beyond Django admin.
- Production backup/restore procedures and monitored uptime checks.

## 9. Revision History

| Version | Date | Description |
|---|---|---|
| 1.0 draft | 2026-12-06 | Consolidated SRS for implemented ReTrack features; deployment link and public test credentials pending Render provisioning. |
