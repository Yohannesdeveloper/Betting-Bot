"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiFetch } from "@/lib/api";

interface IntegrationSetting {
  id: string;
  provider_key: string;
  display_name: string;
  base_url: string;
  is_enabled: boolean;
  compliance_verified: boolean;
}

export default function IntegrationsPage() {
  const { t } = useDashboardLanguage();
  const qc = useQueryClient();
  const [urls, setUrls] = useState<Record<string, string>>({});

  const { data: integrations, isLoading, error } = useQuery({
    queryKey: ["integrations"],
    queryFn: () => apiFetch<IntegrationSetting[]>("/api/v1/integrations"),
  });

  const updateIntegration = useMutation({
    mutationFn: (payload: {
      provider_key: string;
      display_name: string;
      base_url: string;
      is_enabled: boolean;
      compliance_verified: boolean;
    }) =>
      apiFetch("/api/v1/integrations", {
        method: "PUT",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      toast.success("Integration updated.");
      qc.invalidateQueries({ queryKey: ["integrations"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  function saveItem(item: IntegrationSetting, overrides?: Partial<Pick<IntegrationSetting, "is_enabled" | "compliance_verified">>) {
    const nextCompliance = overrides?.compliance_verified ?? item.compliance_verified;
    const nextEnabled = nextCompliance ? (overrides?.is_enabled ?? item.is_enabled) : false;
    updateIntegration.mutate({
      provider_key: item.provider_key,
      display_name: item.display_name,
      base_url: urls[item.provider_key] ?? item.base_url,
      is_enabled: nextEnabled,
      compliance_verified: nextCompliance,
    });
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("integrationsTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("integrationsSubtitle")}</p>
      </div>

      {error && (
        <Card className="border-destructive">
          <CardHeader>
            <CardTitle className="text-destructive text-base">Failed to load integrations</CardTitle>
            <CardDescription>{(error as Error).message}</CardDescription>
          </CardHeader>
        </Card>
      )}

      {isLoading && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Loading integrations...</CardTitle>
          </CardHeader>
        </Card>
      )}

      {!isLoading && !error && integrations?.length === 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">No integrations configured</CardTitle>
            <CardDescription>
              The integration_settings table has no rows yet. Click below to create the default External Affiliate Platform entry.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button
              disabled={updateIntegration.isPending}
              onClick={() =>
                updateIntegration.mutate({
                  provider_key: "external_affiliate_platform",
                  display_name: "External Affiliate Platform",
                  base_url: "",
                  is_enabled: false,
                  compliance_verified: false,
                })
              }
            >
              Initialize External Affiliate Platform
            </Button>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4">
        {integrations?.map((item) => (
          <Card key={item.id}>
            <CardHeader className="flex-row items-center justify-between">
              <div>
                <CardTitle>{item.display_name}</CardTitle>
                <CardDescription>{item.provider_key}</CardDescription>
              </div>
              <div className="flex gap-2">
                <Badge variant={item.compliance_verified ? "success" : "warning"}>
                  {item.compliance_verified ? t("complianceVerified") : t("pendingVerification")}
                </Badge>
                <Badge variant={item.is_enabled ? "success" : "outline"}>
                  {item.is_enabled ? t("enabled") : t("disabled")}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex gap-2">
                <Input
                  placeholder="https://authorized-destination.example.com"
                  value={urls[item.provider_key] ?? item.base_url ?? ""}
                  onChange={(e) => setUrls((prev) => ({ ...prev, [item.provider_key]: e.target.value }))}
                />
                <Button onClick={() => saveItem(item)} disabled={updateIntegration.isPending}>
                  {t("saveUrl")}
                </Button>
              </div>
              <div className="flex flex-wrap items-center gap-6 text-sm">
                <label className="flex items-center gap-2 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    className="h-4 w-4 accent-primary"
                    checked={item.compliance_verified}
                    disabled={updateIntegration.isPending}
                    onChange={(e) => saveItem(item, { compliance_verified: e.target.checked })}
                  />
                  <span>{t("complianceVerified")}</span>
                </label>
                <label
                  className={`flex items-center gap-2 select-none ${
                    item.compliance_verified ? "cursor-pointer" : "cursor-not-allowed opacity-50"
                  }`}
                >
                  <input
                    type="checkbox"
                    className="h-4 w-4 accent-primary"
                    checked={item.is_enabled}
                    disabled={!item.compliance_verified || updateIntegration.isPending}
                    onChange={(e) => saveItem(item, { is_enabled: e.target.checked })}
                  />
                  <span>{t("enabled")}</span>
                </label>
              </div>
              <p className="text-xs text-muted-foreground">{t("integrationsNote")}</p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
