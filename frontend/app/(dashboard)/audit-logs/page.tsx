"use client";

import { useQuery } from "@tanstack/react-query";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { EmptyState } from "@/components/shared/EmptyState";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";

interface AuditLog {
  id: string;
  actor_type: string;
  actor_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  created_at: string;
}

export default function AuditLogsPage() {
  const { t } = useDashboardLanguage();
  const { data: logs } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => apiFetch<AuditLog[]>("/api/v1/audit-logs?limit=100"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("auditTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("auditSubtitle")}</p>
      </div>

      {!logs?.length ? (
        <EmptyState title={t("noAuditTitle")} description={t("noAuditDesc")} />
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b border-border bg-muted/50 text-left text-xs uppercase text-muted-foreground">
                <tr>
                  <th className="p-3">{t("thTime")}</th>
                  <th className="p-3">{t("thActor")}</th>
                  <th className="p-3">{t("thAction")}</th>
                  <th className="p-3">{t("thResource")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="p-3 text-xs text-muted-foreground">{new Date(l.created_at).toLocaleString()}</td>
                    <td className="p-3"><Badge variant="outline">{l.actor_type}</Badge> <span className="font-mono text-xs">{l.actor_id || "—"}</span></td>
                    <td className="p-3 font-medium">{l.action}</td>
                    <td className="p-3 text-xs font-mono">{l.resource_type} {l.resource_id ? `(${l.resource_id})` : ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
