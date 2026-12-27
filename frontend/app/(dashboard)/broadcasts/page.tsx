"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Send, Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { EmptyState } from "@/components/shared/EmptyState";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { apiFetch } from "@/lib/api";

interface Broadcast {
  id: string;
  title: string;
  status: string;
  scheduled_at: string | null;
  total_targeted: number;
  sent_count: number;
  failed_count: number;
}

interface Template {
  id: string;
  name: string;
  title_en: string;
  body_en: string;
  title_am: string;
  body_am: string;
}

interface MediaAsset {
  id: string;
  file_name: string;
  media_type: string;
}

export default function BroadcastsPage() {
  const { t } = useDashboardLanguage();
  const qc = useQueryClient();
  const [templateId, setTemplateId] = useState("");
  const [mediaAssetId, setMediaAssetId] = useState("");
  const [title, setTitle] = useState("");
  const [contentEn, setContentEn] = useState("");
  const [contentAm, setContentAm] = useState("");
  const [scheduledAt, setScheduledAt] = useState("");
  const [deleteTarget, setDeleteTarget] = useState<Broadcast | null>(null);

  const { data: broadcasts } = useQuery({
    queryKey: ["broadcasts"],
    queryFn: () => apiFetch<Broadcast[]>("/api/v1/broadcasts"),
  });

  const { data: templates } = useQuery({
    queryKey: ["templates"],
    queryFn: () => apiFetch<Template[]>("/api/v1/templates"),
  });

  const { data: mediaAssets } = useQuery({
    queryKey: ["media-assets"],
    queryFn: () => apiFetch<MediaAsset[]>("/api/v1/media"),
  });

  function applyTemplate(id: string) {
    setTemplateId(id);
    const tpl = templates?.find((x) => x.id === id);
    if (!tpl) return;
    setTitle(tpl.name);
    setContentEn(`<b>${tpl.title_en}</b>\n\n${tpl.body_en}`);
    setContentAm(`<b>${tpl.title_am}</b>\n\n${tpl.body_am}`);
  }

  const createBroadcast = useMutation({
    mutationFn: () =>
      apiFetch("/api/v1/broadcasts", {
        method: "POST",
        body: JSON.stringify({
          title,
          template_id: templateId || null,
          media_asset_id: mediaAssetId || null,
          content_en: contentEn,
          content_am: contentAm,
          scheduled_at: scheduledAt ? new Date(scheduledAt).toISOString() : null,
          target_audience: { languages: ["en", "am"], subscribed_only: true },
        }),
      }),
    onSuccess: () => {
      toast.success("Broadcast saved.");
      setTemplateId("");
      setMediaAssetId("");
      setTitle("");
      setContentEn("");
      setContentAm("");
      setScheduledAt("");
      qc.invalidateQueries({ queryKey: ["broadcasts"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const sendNow = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/broadcasts/${id}/send-now`, { method: "POST" }),
    onSuccess: () => {
      toast.success("Broadcast sent.");
      qc.invalidateQueries({ queryKey: ["broadcasts"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const cancelBroadcast = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/broadcasts/${id}/cancel`, { method: "POST" }),
    onSuccess: () => {
      toast.success("Broadcast cancelled.");
      qc.invalidateQueries({ queryKey: ["broadcasts"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const deleteBroadcast = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/broadcasts/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      toast.success("Broadcast deleted.");
      setDeleteTarget(null);
      qc.invalidateQueries({ queryKey: ["broadcasts"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("broadcastsTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("broadcastsSubtitle")}</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("createBroadcast")}</CardTitle>
          <CardDescription>{t("createBroadcastDesc")}</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-2">
          <select
            className="h-9 rounded-md border border-border bg-card px-3 text-sm md:col-span-2"
            value={templateId}
            onChange={(e) => applyTemplate(e.target.value)}
          >
            <option value="">{t("loadTemplateOpt")}</option>
            {templates?.map((tpl) => (
              <option key={tpl.id} value={tpl.id}>{tpl.name}</option>
            ))}
          </select>
          <Input placeholder={t("campaignTitlePlaceholder")} value={title} onChange={(e) => setTitle(e.target.value)} />
          <Input type="datetime-local" value={scheduledAt} onChange={(e) => setScheduledAt(e.target.value)} />
          <Textarea placeholder={t("enContentPlaceholder")} value={contentEn} onChange={(e) => setContentEn(e.target.value)} />
          <Textarea placeholder={t("amContentPlaceholder")} value={contentAm} onChange={(e) => setContentAm(e.target.value)} />
          <select
            className="h-9 rounded-md border border-border bg-card px-3 text-sm md:col-span-2"
            value={mediaAssetId}
            onChange={(e) => setMediaAssetId(e.target.value)}
          >
            <option value="">{t("attachMediaOpt")}</option>
            {mediaAssets?.map((a) => (
              <option key={a.id} value={a.id}>{a.file_name} ({a.media_type})</option>
            ))}
          </select>
          <div className="md:col-span-2">
            <Button onClick={() => createBroadcast.mutate()} disabled={!title || !contentEn || !contentAm}>
              {scheduledAt ? t("scheduleBroadcast") : t("saveDraft")}
            </Button>
          </div>
        </CardContent>
      </Card>

      {!broadcasts?.length ? (
        <EmptyState title={t("noBroadcastsTitle")} description={t("noBroadcastsDesc")} />
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b border-border bg-muted/50 text-left text-xs uppercase text-muted-foreground">
                <tr>
                  <th className="p-3">{t("thTitle")}</th>
                  <th className="p-3">{t("thStatus")}</th>
                  <th className="p-3">{t("thScheduled")}</th>
                  <th className="p-3">{t("thDeliveryStats")}</th>
                  <th className="p-3 text-right">{t("thActions")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {broadcasts.map((b) => (
                  <tr key={b.id}>
                    <td className="p-3 font-medium">{b.title}</td>
                    <td className="p-3">
                      <Badge variant={b.status === "completed" ? "success" : b.status === "cancelled" ? "destructive" : "default"}>
                        {b.status}
                      </Badge>
                    </td>
                    <td className="p-3 text-xs text-muted-foreground">
                      {b.scheduled_at ? new Date(b.scheduled_at).toLocaleString() : t("draftLabel")}
                    </td>
                    <td className="p-3 font-mono text-xs">
                      {b.total_targeted} / {b.sent_count} / {b.failed_count}
                    </td>
                    <td className="p-3 text-right space-x-2">
                      {(b.status === "draft" || b.status === "scheduled") && (
                        <Button size="sm" onClick={() => sendNow.mutate(b.id)} disabled={sendNow.isPending}>
                          <Send className="h-3.5 w-3.5" /> {t("sendNow")}
                        </Button>
                      )}
                      {(b.status === "scheduled" || b.status === "processing") && (
                        <Button size="sm" variant="outline" onClick={() => cancelBroadcast.mutate(b.id)}>
                          {t("cancel")}
                        </Button>
                      )}
                      <Button size="icon" variant="ghost" aria-label={t("delete")} onClick={() => setDeleteTarget(b)}>
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <ConfirmDialog
        open={!!deleteTarget}
        title={t("deleteBroadcastTitle")}
        description={`${deleteTarget?.title}`}
        confirmLabel={t("delete")}
        destructive
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && deleteBroadcast.mutate(deleteTarget.id)}
      />
    </div>
  );
}
