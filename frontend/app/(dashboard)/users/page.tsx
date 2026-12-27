"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Search, Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { EmptyState } from "@/components/shared/EmptyState";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { apiFetch } from "@/lib/api";
import { createSupabaseBrowserClient } from "@/lib/supabase";
import type { PaginatedUsers, TelegramUser } from "@/types";

export default function UsersPage() {
  const { t } = useDashboardLanguage();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [language, setLanguage] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [deleteTarget, setDeleteTarget] = useState<TelegramUser | null>(null);

  const queryParams = new URLSearchParams({
    page: String(page),
    page_size: "20",
    ...(search ? { search } : {}),
    ...(language ? { language } : {}),
    ...(status ? { account_status: status } : {}),
  }).toString();

  const { data, isLoading } = useQuery({
    queryKey: ["users", queryParams],
    queryFn: () => apiFetch<PaginatedUsers>(`/api/v1/users?${queryParams}`),
  });

  const anonymizeMutation = useMutation({
    mutationFn: (userId: string) =>
      apiFetch(`/api/v1/users/${userId}/deletion-request`, { method: "POST" }),
    onSuccess: () => {
      toast.success("User data anonymized.");
      setDeleteTarget(null);
      qc.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, account_status }: { id: string; account_status: string }) =>
      apiFetch(`/api/v1/users/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ account_status }),
      }),
    onSuccess: () => {
      toast.success("Account status updated.");
      qc.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  async function handleExportCsv() {
    const supabase = createSupabaseBrowserClient();
    const { data: sessionData } = await supabase.auth.getSession();
    const token = sessionData.session?.access_token;
    const base = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
    const res = await fetch(`${base}/api/v1/users/export`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      toast.error("Failed to export users.");
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "telegram_users.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{t("usersTitle")}</h1>
          <p className="text-sm text-muted-foreground">{t("usersSubtitle")}</p>
        </div>
        <Button variant="outline" onClick={handleExportCsv}>
          <Download className="h-4 w-4" /> {t("exportCsv")}
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm">{t("filters")}</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              className="pl-8"
              placeholder={t("searchUsersPlaceholder")}
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <select
            className="h-9 rounded-md border border-border bg-card px-3 text-sm"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
          >
            <option value="">{t("allLanguages")}</option>
            <option value="en">{t("english")}</option>
            <option value="am">{t("amharic")}</option>
          </select>
          <select
            className="h-9 rounded-md border border-border bg-card px-3 text-sm"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">{t("allStatuses")}</option>
            <option value="active">{t("active")}</option>
            <option value="suspended">{t("suspended")}</option>
            <option value="deletion_requested">{t("deletionRequested")}</option>
            <option value="anonymized">{t("anonymized")}</option>
          </select>
        </CardContent>
      </Card>

      {isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : !data?.items.length ? (
        <EmptyState title={t("noUsersTitle")} description={t("noUsersDesc")} />
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b border-border bg-muted/50 text-left text-xs uppercase text-muted-foreground">
                <tr>
                  <th className="p-3">{t("thTelegramId")}</th>
                  <th className="p-3">{t("thUser")}</th>
                  <th className="p-3">{t("thLang")}</th>
                  <th className="p-3">{t("thSubscribed")}</th>
                  <th className="p-3">{t("thConsent")}</th>
                  <th className="p-3">{t("thStatus")}</th>
                  <th className="p-3 text-right">{t("thActions")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {data.items.map((u) => (
                  <tr key={u.id} className="hover:bg-muted/30">
                    <td className="p-3 font-mono text-xs">{u.telegram_user_id}</td>
                    <td className="p-3">
                      <div className="font-medium">{u.first_name || "—"} {u.last_name || ""}</div>
                      <div className="text-xs text-muted-foreground">{u.username ? `@${u.username}` : "—"}</div>
                    </td>
                    <td className="p-3 uppercase">{u.preferred_language}</td>
                    <td className="p-3">
                      <Badge variant={u.is_subscribed ? "success" : "outline"}>
                        {u.is_subscribed ? t("subscribed") : t("optedOut")}
                      </Badge>
                    </td>
                    <td className="p-3">
                      <Badge variant={u.consent_status === "granted" ? "success" : "warning"}>
                        {u.consent_status}
                      </Badge>
                    </td>
                    <td className="p-3">{u.account_status}</td>
                    <td className="p-3 text-right space-x-2">
                      {u.account_status === "active" ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => statusMutation.mutate({ id: u.id, account_status: "suspended" })}
                        >
                          {t("suspend")}
                        </Button>
                      ) : u.account_status === "suspended" ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => statusMutation.mutate({ id: u.id, account_status: "active" })}
                        >
                          {t("activate")}
                        </Button>
                      ) : null}
                      {u.account_status !== "anonymized" && (
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(u)}>
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between border-t border-border p-3 text-xs text-muted-foreground">
            <span>{t("totalLabel")}: {data.total}</span>
            <div className="space-x-2">
              <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                {t("previous")}
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={page * data.page_size >= data.total}
                onClick={() => setPage((p) => p + 1)}
              >
                {t("next")}
              </Button>
            </div>
          </div>
        </Card>
      )}

      <ConfirmDialog
        open={!!deleteTarget}
        title={t("deleteUserTitle")}
        description={t("deleteUserDesc")}
        confirmLabel={t("anonymizeUser")}
        destructive
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && anonymizeMutation.mutate(deleteTarget.id)}
      />
    </div>
  );
}
