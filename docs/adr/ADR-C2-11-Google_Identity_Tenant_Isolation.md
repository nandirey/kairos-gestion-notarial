# ADR-C2-11: Google Identity & Tenant Isolation

## Status
Accepted

## Context
As KAIROS evolves into a multi-tenant platform, the Automation Engine must interact with external resources (like Google Workspace) without conflating the platform's identity, the administrative identity, and the tenant's identity. 

We must strictly separate:
1. **Administrative Identity (Owner):** e.g., `kairos.owner@gmail.com`. Used strictly for GCP billing, IAM, and project management. Never executes workflows.
2. **Workload Identity (Service Accounts):** e.g., `kairos-dev-automation@...`. Used by the Automation Engine to authenticate with external APIs. It acts purely as a technical conduit.
3. **Tenant-Owned Identity (Resource Owner Identity):** e.g., `ccayasociados@gmail.com` or a Workspace Domain. The actual owner and authorizer of the external resources (folders, docs).

Esta separación se estructura visualmente de la siguiente manera:

```text
KAIROS
│
├── Administrative Identity
│   └── kairos.ownered@gmail.com
│
├── GCP Project
│   └── kairos-platform-506711
│
├── Workload Identity
│   └── kairos-dev-automation@...
│
├── Tenant A
│   └── ccayasociados@gmail.com
│       └── KAIROS_TEST
│
└── Future Tenant B
    └── cliente-b@...
        └── KAIROS_TEST
```

## Decision
We establish **Tenant Identity Isolation** as a fundamental architectural invariant.

### Conceptual Model

Mientras que para entornos de DEV puede existir un `GOOGLE_KAIROS_TEST_FOLDER_ID` a nivel de `.env`, el modelo definitivo debe ser gestionado a nivel de base de datos para habilitar un verdadero multi-tenant:

```text
Tenant
  │
  └── GoogleWorkspaceConnection
          │
          ├── provider = google
          ├── credential_ref
          ├── scopes
          └── resource_bindings
                 │
                 ├── EXPEDIENTE_DOCUMENTS
                 ├── TEMPLATES
                 ├── GENERATED_DOCUMENTS
                 └── ARCHIVE
```

Así posteriormente tendremos entornos aislados:

```text
TENANT A
 └── Google Connection A
      └── folders A

TENANT B
 └── Google Connection B
      └── folders B

TENANT C
 └── Google Connection C
      └── folders C
```

Esto es lo que realmente convierte a KAIROS en multi-tenant, funcionando sin modificar el `Decision Engine`, `Automation Engine` ni `Workflow Engine`.

### Invariants

- **I-C2-11-01 (Identity):** Human identities never execute Automation workflows.
- **I-C2-11-02 (Tenant):** Every external effect is tenant-bound. `tenant_id` must be structurally required from `ActionIntent` down to the `Provider`.
- **I-C2-11-03 (Authorization):** Every external provider connection has an explicit authorization context (`AuthorizationGrant`).
- **I-C2-11-04 (Resource):** Resources are resolved through `TenantBinding` + `ResourceBinding`, never directly from business rules (e.g. no hardcoded `folder_id`).
- **I-C2-11-05 (Isolation):** A tenant can access only resources explicitly bound to that tenant. Cross-tenant access is physically rejected at the resolver boundary.
- **I-C2-11-06 (Least Privilege):** Workload identities receive only the permissions required for their capabilities.
- **I-C2-11-07 (Auditability):** Every external effect is reconstructible from `Tenant` → `Connection` → `Binding` → `Action` → `Execution` → `Provider Resource`.
- **I-C2-11-08 (Cryptographic Traceability):** Tenant binding participates in the execution integrity chain (`tenant_binding_hash`).

### The Execution Trace Chain
With the introduction of multi-tenancy, the trace chain expands to guarantee that a decision for Tenant A cannot accidentally execute on Tenant B without breaking the hash:
`context_hash` → `policy_hash` → `decision_hash` → `action_hash` → `tenant_binding_hash` → `request_hash` → `execution_hash` → `result_hash`

### Advertencia Importante sobre Service Accounts
Hay una diferencia que debemos tener presente para el diseño futuro.

Cuando una Service Account crea un archivo utilizando Drive API, el archivo puede pertenecer a la propia Service Account. Google documenta que los archivos creados con una Service Account quedan bajo su propiedad y no aparecen automáticamente en el Drive de otros usuarios (a menos que el contenedor lo dicte o se transfiera la propiedad).

Por eso, nuestro escenario de C2.1 debe diseñarse cuidadosamente para que los documentos se creen **dentro de la carpeta del Tenant compartida con la Service Account**, y luego verificar físicamente quién resulta propietario y cómo aparece el recurso en el Drive del Tenant.

**Evolución Empresarial:**
Para una arquitectura empresarial posterior, podríamos evolucionar hacia Shared Drives, OAuth por tenant o, cuando corresponda, Domain-Wide Delegation. Sin embargo, **no introduciremos Domain-Wide Delegation ahora**. Es demasiado poder para nuestro primer piloto.

### Quality Gates
The following Quality Gates must pass to certify this boundary:
- **QG-C33:** Least Privilege
- **QG-C34:** Tenant Boundary Enforcement (Tenant ID structurally validated)
- **QG-C35:** Cross-Tenant Isolation (Tenant A requesting Resource B is rejected)
- **QG-C36:** Tenant Binding Hash Integrity
- **QG-C37:** Authorization Traceability

## Consequences
- **Positive:** True multi-tenant architecture. KAIROS can safely operate on `Client A` and `Client B` simultaneously.
- **Positive:** Cryptographic proof of tenant isolation via `tenant_binding_hash`.
- **Positive:** Clear audit trails backed by explicit `AuthorizationGrants`.
- **Security Constraint:** A compromise of a tenant's authorized resources must not grant access to KAIROS control-plane resources or other tenants, assuming the configured isolation boundaries remain intact. lateral movement is prevented.
- **Development Constraint:** No ActionIntent can be generated or processed without a valid `tenant_id`.
