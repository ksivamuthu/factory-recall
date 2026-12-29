# policy-documents Specification

## Purpose
Let policyholders read their own insurance policy documents through any channel.

## Requirements

### Requirement: Policy document access
The service SHALL return the documents of an active policy to the policyholder who owns it.

#### Scenario: Owner reads an active policy
- **WHEN** a policyholder asks for the documents of their own active policy
- **THEN** the service returns those documents

### Requirement: Access restrictions
The service SHALL NOT return documents to anyone other than the policyholder, and SHALL NOT return restricted documents.

#### Scenario: Someone else asks
- **WHEN** a signed-in user asks for the documents of a policy they do not own
- **THEN** the service refuses the request and returns no documents

#### Scenario: Restricted document
- **WHEN** a policy has a restricted document
- **THEN** the service does not list it
