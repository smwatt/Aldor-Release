-- A package can reexport the global kind and domain without a runtime member.
#include "axllib"
#library Provider "provider.ao"
ExternalKindAlias == AliasIdentityAgain$Provider;
ExternalDomainAlias == AliasExported128$Provider;
