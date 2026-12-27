"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";

interface BotSetting {
  id: string;
  key: string;
  value: unknown;
  description: string | null;
}

export default function SettingsPage() {
  const { t } = useDashboardLanguage();
  const qc = useQueryClient();

  const { data: settings } = useQuery({
    queryKey: ["bot-settings"],
    queryFn: () => apiFetch<BotSetting[]>("/api/v1/bot-content/settings"),
  });

  const toggleSetting = useMutation({
    mutationFn: ({ key, value }: { key: string; value: unknown }) =>
      apiFetch("/api/v1/bot-content/settings", {
        method: "PUT",
        body: JSON.stringify({ key, value }),
      }),
    onSuccess: () => {
      toast.success("Setting updated.");
      qc.invalidateQueries({ queryKey: ["bot-settings"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("settingsTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("settingsSubtitle")}</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {settings?.map((s) => (
          <Card key={s.id}>
            <CardHeader>
              <CardTitle className="font-mono text-sm">{s.key}</CardTitle>
              <CardDescription>{s.description || ""}</CardDescription>
            </CardHeader>
            <CardContent className="flex items-center justify-between gap-2">
              <code className="rounded bg-muted px-2 py-1 text-xs">{JSON.stringify(s.value)}</code>
              {typeof s.value === "boolean" && (
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => toggleSetting.mutate({ key: s.key, value: !s.value })}
                >
                  {s.value ? t("disableBtn") : t("enableBtn")}
                </Button>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
