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
  const [baseUrl, setBaseUrl] = useState("");

  const { data: integrations } = useQuery({
    queryKey: ["integrations"],
    queryFn: () => apiFetch<IntegrationSetting[]>("/api/v1/integrations"),
  });

  const updateIntegration = useMutation({
    mutationFn: (item: IntegrationSetting) =>
      apiFetch("/api/v1/integrations", {
        method: "PUT",
        body: JSON.stringify({
          provider_key: item.provider_key,
          display_name: item.display_name,
          base_url: baseUrl || item.base_url,
          is_enabled: item.is_enabled,
          compliance_verified: item.compliance_verified,
        }),
      }),
    onSuccess: () => {
      toast.success("Integration updated.");
      qc.invalidateQueries({ queryKey: ["integrations"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("integrationsTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("integrationsSubtitle")}</p>
      </div>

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
                  placeholder={item.base_url || "https://authorized-destination.example.com"}
                  value={baseUrl}
                  onChange={(e) => setBaseUrl(e.target.value)}
                />
                <Button onClick={() => updateIntegration.mutate(item)}>{t("saveUrl")}</Button>
              </div>
              <p className="text-xs text-muted-foreground">{t("integrationsNote")}</p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
