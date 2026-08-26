BUILD_ID: arena2-188d21ae46c91de1

## Which MAgPIE modules use FRA-calibrated forest growth curves?

**Status**: Documentation not available in this environment.

The AI documentation corpus at `.arena2/b/` contains placeholder documentation that references structural indexes under `scaffold/`, but those indexes are not populated in this environment. The full module documentation files (e.g., `modules/module_32.md`, `modules/module_52.md`, `core_docs/Data_Flow.md`, `core_docs/Module_Dependencies.md`) all return the message:

> "Full documentation for this file is not available in this environment. Machine-generated structural indexes (role map, module index, sets index) are under `scaffold/`."

The referenced scaffold files do not exist at this location.

Additionally, per the protocol for this environment, raw GAMS model source code under `.arena2/b/magpie_mirror` is not accessible for verification.

### What would be needed to answer this question:

To identify which modules consume the parameters `pm_carbon_density_secdforest_ac` and `pm_carbon_density_plantation_ac`, I would need:

1. **Module dependency documentation** showing parameter flow between modules
2. **Module 52 (Carbon) documentation** explaining the FRA calibration process for these parameters
3. **Forest/timber module documentation** (likely Module 32 for forestry, Module 73 for timber) showing consumption of these calibrated parameters

### Recommendation:

Consult the full magpie-agent documentation repository (not this test environment) at `<agent-root>/modules/` and `core_docs/` with the workflow from AGENT.md Step 1 (check Module_Dependencies.md, then module-specific documentation for modules involved in forest carbon and growth modeling).
