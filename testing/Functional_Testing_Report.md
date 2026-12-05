# CK Real Estate - Functional Testing Report

## 1. Introduction

This report documents the functional testing performed
on the CK Real Estate Django application to verify
property management, authentication, form validation,
and role-based access control.

## 2. Testing Environment

- Testing date: December 5, 2026
- Operating system: Windows
- Development environment: Visual Studio Code
- Python version: 3.12.10
- Django version: 5.2.19
- Database: SQLite
- Testing environment: Local development server
- Application URL: http://127.0.0.1:8000/

## 3. Testing Objectives

- Verify public homepage accessibility.
- Validate administrator and realtor authentication.
- Verify property creation, viewing, editing and deletion.
- Validate required property information fields.
- Verify property photograph retrieval.
- Evaluate role-based access restrictions.
- Verify logout and session protection.

## 4. Functional Testing Results

| Test ID | Functionality | Result |
|---|---|---|
| TC-001 | Public homepage | Passed |
| TC-002 | Administrator login | Passed |
| TC-003 | Administration dashboard | Passed |
| TC-004 | Create property listing | Passed |
| TC-005 | View property listings | Passed |
| TC-006 | Edit property listing | Passed |
| TC-007 | Retrieve property photographs | Passed |
| TC-008 | Property status persistence | Pending |
| TC-009 | Delete property listing | Passed |
| TC-010 | Required field validation | Passed |
| TC-011 | Realtor access permissions | Partially verified |
| TC-012 | Logout functionality | Passed |
| TC-013 | Invalid login credentials | Passed |

## 5. Property Management Testing

Two sample property listings were created in the local
database. The application successfully supported
creating, viewing, updating and deleting listings.

The second property was deleted successfully while
the original property remained in the database.

## 6. Authentication and Security Testing

Valid administrator and realtor credentials allowed
successful access to the application.

Invalid credentials were rejected with an appropriate
error message.

The restricted realtor account could view and edit
property listings but could not directly access user
administration. The application returned HTTP 403
Forbidden when unauthorized access was attempted.

## 7. Image Retrieval Testing

Four sample property photographs were retrieved
successfully. The development server returned HTTP
200 responses for all four image requests.

## 8. Form Validation

The application rejected an incomplete property
listing and displayed required field validation
messages for address, price and description.

## 9. Outstanding Testing

- Verify property status persistence.
- Verify restricted access to group administration.
- Verify property creation and deletion as a realtor.
- Verify remaining required fields.
- Verify production deployment functionality.

## 10. Conclusion

The CK Real Estate application demonstrated successful
core property management, authentication, validation,
and access control functionality in the local testing
environment.

No failures were observed in the completed tests.
Outstanding tests require additional verification.

## 11. Supporting Testing Evidence

### 11.1 Public Homepage
The public homepage was successfully accessed.
![Public Homepage](screenshots/01-homepage.png)

### 11.2 Realtor Login
The realtor authentication interface loaded successfully.
![Realtor Login](screenshots/02-realtor-login.png)

### 11.3 Administrator Dashboard
The administrator successfully accessed the dashboard.
![Administrator Dashboard](screenshots/03-admin-dashboard.png)

### 11.4 Property Creation
A new property listing was successfully created.
![Property Creation](screenshots/04-create-listing.png)

### 11.5 Property Modification
An existing property listing was successfully updated.
![Property Modification](screenshots/05-update-listing.png)

### 11.6 Property Deletion
The selected sample property was successfully deleted.
![Property Deletion](screenshots/06-delete-listing.png)

### 11.7 Required Field Validation
The application rejected an incomplete property listing.
![Required Field Validation](screenshots/07-field-validation.png)

### 11.8 Invalid Login Credentials
The application correctly rejected invalid credentials.
![Invalid Login](screenshots/08-invalid-login.png)

### 11.9 Restricted Realtor Dashboard
The realtor dashboard displayed only authorized property management functionality.
![Restricted Realtor Dashboard](screenshots/09-realtor-dashboard.png)

### 11.10 Unauthorized Access Protection
The restricted realtor received HTTP 403 Forbidden when attempting to access user administration.
![Forbidden Access](screenshots/10-forbidden-access.png)

### 11.11 Realtor Property Modification
The restricted realtor successfully modified an existing property listing.
![Realtor Property Modification](screenshots/11-realtor-update.png)

### 11.12 Automated Testing Results
All 13 existing Django automated tests passed in 3.884 seconds.
![Automated Testing Results](screenshots/12-automated-tests.png)

