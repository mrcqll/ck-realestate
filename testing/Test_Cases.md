# CK Real Estate - Functional Test Cases

## Test Execution Details

- Date: December 5, 2026
- Test environment: Local Django development server
- Testing method: Manual and automated testing

| ID | Test scenario | Expected result | Actual result | Status |
|---|---|---|---|---|
| TC-001 | Open public homepage | Homepage loads | Homepage displayed | Passed |
| TC-002 | Login as administrator | Dashboard opens | Login successful | Passed |
| TC-003 | Open admin dashboard | Admin sections displayed | Sections displayed | Passed |
| TC-004 | Create property | Property saved | Success message displayed | Passed |
| TC-005 | View properties | Saved listings displayed | Listings displayed | Passed |
| TC-006 | Edit property | Changes saved | Success message displayed | Passed |
| TC-007 | Retrieve photos | Images retrieved | Four HTTP 200 responses | Passed |
| TC-008 | Update property status | Status retained | Not yet verified | Pending |
| TC-009 | Delete sample property | Selected property removed | One listing deleted | Passed |
| TC-010 | Submit incomplete form | Validation errors displayed | Required field errors displayed | Passed |
| TC-011A | Login as realtor | Restricted dashboard opens | Properties section displayed | Passed |
| TC-011B | Access Users as realtor | HTTP 403 | HTTP 403 Forbidden | Passed |
| TC-011C | Access Groups as realtor | HTTP 403 | Not yet verified | Pending |
| TC-011D | View listings as realtor | Access allowed | Listings displayed | Passed |
| TC-011E | Edit listing as realtor | Changes saved | Success message displayed | Passed |
| TC-011F | Create listing as realtor | Listing saved | Not yet verified | Pending |
| TC-011G | Delete listing as realtor | Listing removed | Not yet verified | Pending |
| TC-012 | Logout and reopen admin | Login required | Redirected to login | Passed |
| TC-013 | Enter incorrect password | Login rejected | Error message displayed | Passed |
| TC-014 | Run automated Django tests | All tests pass | 13 of 13 passed | Passed |

## Test Evidence

Supporting screenshots should be stored in the
screenshots directory after sensitive information
has been removed.

## Final Assessment

The completed tests demonstrate that core application
functionality is working in the local environment.
Pending tests must be completed before declaring
full functional and security verification.
