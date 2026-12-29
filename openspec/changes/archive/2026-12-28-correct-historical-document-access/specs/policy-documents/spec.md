## MODIFIED Requirements

### Requirement: Policy document access
The service SHALL return the documents of a policy to the policyholder who owns it when the policy is active, or when it ended within the last seven years.

#### Scenario: Owner reads an active policy
- **WHEN** a policyholder asks for the documents of their own active policy
- **THEN** the service returns those documents

#### Scenario: Owner reads an eligible historical policy
- **WHEN** a policyholder asks for the documents of their own policy that ended within the last seven years
- **THEN** the service returns those documents

#### Scenario: Policy ended too long ago
- **WHEN** a policyholder asks for the documents of their own policy that ended more than seven years ago
- **THEN** the service returns no documents
