# Ontaix V2 development environment, France Central, in rg-ontaix-v2-dev-frc.
# Ontaix V2 has resource groups of its own and shares none with v1.
# subscription_id and ci_principal_id are supplied by CI (TF_VAR_subscription_id,
# TF_VAR_ci_principal_id) or by the owner locally from infra/scripts/ontaix-ci.env; neither is
# committed.
project        = "ontaix-v2"
location       = "francecentral"
location_short = "frc"
environment    = "dev"
owner          = "slim.farhani"
owner_email    = "slim.farhani@insight.com"
# The planned end of the pilot; reviewed monthly.
expires_on = "2027-08-31"

owner_principal_id = "f96c0bc9-02ac-48da-999d-ca0092c3c362"

# The dev environment is estimated at about EUR 450 a month with two nodes (EUR 245 with one,
# EUR 660 with three). Alerts at 80% (actual) and 100% (forecast) of this amount.
monthly_budget_eur = 500

aks_node_vm_size   = "Standard_D4s_v5"
aks_node_count_min = 1
aks_node_count_max = 3

postgres_sku_name   = "B_Standard_B2s"
postgres_storage_mb = 32768

foundry_public_network_access_enabled = true
foundry_deployment_name               = "gpt-6-sol"
foundry_model_version                 = "2026-09-22"
foundry_deployment_sku                = "DataZoneStandard"
# 300,000 tokens and 300 requests per minute. The subscription's quota for
# OpenAI.DataZoneStandard.gpt-6-sol in France Central is 3,333 units and v1's deployment holds
# 3,000 of them (read-only check of 2026-12-17), so this deployment fits in the 333 left without
# a quota request. Capacity on this SKU is not billed; usage is.
foundry_deployment_capacity = 300

# The public address of Ontaix V2 dev: ontaix-v2-dev.francecentral.cloudapp.azure.com. v1 holds
# the label ontaix-dev in this region. DNS_LABEL in .github/workflows/deploy.yml is the same value.
ingress_dns_label = "ontaix-v2-dev"

# Teach extraction models: Claude, GlobalStandard in Sweden Central (not EU data zone).
# Versions as listed by `az cognitiveservices model list --location swedencentral` on 2026-09-29.
foundry_claude_location = "swedencentral"
foundry_claude_organization = {
  name         = "Insight"
  country_code = "FR"
  industry     = "technology"
}
foundry_claude_deployments = {
  "claude-fable-5-1"  = { model_version = "1", capacity = 50 }
  "claude-sonnet-5-5" = { model_version = "2", capacity = 50 }
  "claude-sonnet-5"   = { model_version = "2", capacity = 50 }
}

# Kubernetes access: Entra ID with Azure RBAC only; local accounts are off, so no static admin
# certificate can be issued.
aks_local_accounts_disabled = true
