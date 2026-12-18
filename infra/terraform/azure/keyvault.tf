resource "azurerm_key_vault" "main" {
  # The compact form keeps the name within Key Vault's 24 characters.
  name                       = "kv-${local.compact}-${local.unique}"
  resource_group_name        = azurerm_resource_group.main.name
  location                   = azurerm_resource_group.main.location
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  purge_protection_enabled   = false
  soft_delete_retention_days = 7
  tags                       = local.tags
}

# Both deployers write secrets: the CI identity and the owner running Terraform locally. The
# grants name fixed principals so the plan is the same whoever runs it; the workload reads.
resource "azurerm_role_assignment" "ci_secrets_officer" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = var.ci_principal_id
  principal_type       = "ServicePrincipal"
}

resource "azurerm_role_assignment" "owner_secrets_officer" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = var.owner_principal_id
  principal_type       = "User"
}

resource "azurerm_role_assignment" "workload_secrets_user" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.workload.principal_id
}

resource "azurerm_key_vault_secret" "postgres_admin_password" {
  name         = "postgres-admin-password"
  value        = random_password.postgres.result
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.ci_secrets_officer, azurerm_role_assignment.owner_secrets_officer]
}

# The administrator's URL: the migration step, the login step and the admin terminal read it;
# the API process does not.
resource "azurerm_key_vault_secret" "database_url" {
  name         = "database-url"
  value        = local.database_url
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.ci_secrets_officer, azurerm_role_assignment.owner_secrets_officer]
}

# The key that signs the drafts of /teach/parse (HMAC-SHA-256, at least 32 characters). Terraform
# generates it, so no value is ever typed or committed; it lives in the state like the database
# passwords. Replacing it (terraform apply -replace=random_password.draft_hmac_key) makes the drafts
# of the last seven days unverifiable, so they can no longer be turned into proposals.
resource "random_password" "draft_hmac_key" {
  length  = 64
  special = false
}

resource "azurerm_key_vault_secret" "draft_hmac_key" {
  name         = "draft-hmac-key"
  value        = random_password.draft_hmac_key.result
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.ci_secrets_officer, azurerm_role_assignment.owner_secrets_officer]
}

# The API's own URL: the one database secret the API process reads.
resource "azurerm_key_vault_secret" "database_url_api" {
  name         = "database-url-api"
  value        = local.database_url_api
  key_vault_id = azurerm_key_vault.main.id
  depends_on   = [azurerm_role_assignment.ci_secrets_officer, azurerm_role_assignment.owner_secrets_officer]
}
