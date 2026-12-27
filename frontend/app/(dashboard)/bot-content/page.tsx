"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { apiFetch } from "@/lib/api";

interface BotMessage {
  id: string;
  message_key: string;
  language: "en" | "am";
  content_text: string;
  parse_mode: string;
}

interface MenuItem {
  id: string;
  menu_location: string;
  label_en: string;
  label_am: string;
  action_type: string;
  action_value: string;
  sort_order: number;
  is_active: boolean;
}

interface MediaAsset {
  id: string;
  file_name: string;
  media_type: string;
}

export default function BotContentPage() {
  const { t } = useDashboardLanguage();
  const qc = useQueryClient();
  const [msgKey, setMsgKey] = useState("welcome");
  const [msgLang, setMsgLang] = useState<"en" | "am">("en");
  const [msgText, setMsgText] = useState("");
  const [msgMediaId, setMsgMediaId] = useState("");

  const [labelEn, setLabelEn] = useState("");
  const [labelAm, setLabelAm] = useState("");
  const [actionType, setActionType] = useState("url");
  const [actionValue, setActionValue] = useState("https://");

  const [deleteTarget, setDeleteTarget] = useState<{ kind: "message" | "menu"; id: string; label: string } | null>(null);

  const { data: messages, isLoading: loadingMsgs } = useQuery({
    queryKey: ["bot-messages"],
    queryFn: () => apiFetch<BotMessage[]>("/api/v1/bot-content/messages"),
  });

  const { data: menus } = useQuery({
    queryKey: ["bot-menus"],
    queryFn: () => apiFetch<MenuItem[]>("/api/v1/bot-content/menus"),
  });

  const { data: mediaAssets } = useQuery({
    queryKey: ["media-assets"],
    queryFn: () => apiFetch<MediaAsset[]>("/api/v1/media"),
  });

  const saveMessage = useMutation({
    mutationFn: () =>
      apiFetch("/api/v1/bot-content/messages", {
        method: "PUT",
        body: JSON.stringify({
          message_key: msgKey,
          language: msgLang,
          content_text: msgText,
          parse_mode: "HTML",
          media_asset_id: msgMediaId || null,
          is_active: true,
        }),
      }),
    onSuccess: () => {
      toast.success("Bot message saved.");
      qc.invalidateQueries({ queryKey: ["bot-messages"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const addMenu = useMutation({
    mutationFn: () =>
      apiFetch("/api/v1/bot-content/menus", {
        method: "POST",
        body: JSON.stringify({
          menu_location: "welcome_inline",
          label_en: labelEn,
          label_am: labelAm,
          action_type: actionType,
          action_value: actionValue,
          sort_order: (menus?.length || 0) + 1,
          is_active: true,
          requires_consent: true,
        }),
      }),
    onSuccess: () => {
      toast.success("Menu button added.");
      setLabelEn("");
      setLabelAm("");
      qc.invalidateQueries({ queryKey: ["bot-menus"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const deleteMutation = useMutation({
    mutationFn: async (target: { kind: "message" | "menu"; id: string }) => {
      const path =
        target.kind === "message"
          ? `/api/v1/bot-content/messages/${target.id}`
          : `/api/v1/bot-content/menus/${target.id}`;
      return apiFetch(path, { method: "DELETE" });
    },
    onSuccess: (_, target) => {
      toast.success("Deleted.");
      setDeleteTarget(null);
      qc.invalidateQueries({ queryKey: [target.kind === "message" ? "bot-messages" : "bot-menus"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("botContentTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("botContentSubtitle")}</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>{t("editBotMsgTitle")}</CardTitle>
            <CardDescription>{t("editBotMsgDesc")}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex gap-2">
              <select
                className="h-9 flex-1 rounded-md border border-border bg-card px-3 text-sm"
                value={msgKey}
                onChange={(e) => setMsgKey(e.target.value)}
              >
                <option value="welcome">welcome</option>
                <option value="help">help</option>
                <option value="privacy">privacy</option>
                <option value="support">support</option>
                <option value="subscribe_confirm">subscribe_confirm</option>
                <option value="unsubscribe_confirm">unsubscribe_confirm</option>
                <option value="auto_reply_default">auto_reply_default</option>
              </select>
              <select
                className="h-9 w-28 rounded-md border border-border bg-card px-3 text-sm"
                value={msgLang}
                onChange={(e) => setMsgLang(e.target.value as "en" | "am")}
              >
                <option value="en">{t("english")}</option>
                <option value="am">{t("amharic")}</option>
              </select>
            </div>
            <Textarea
              rows={5}
              placeholder={t("msgPlaceholder")}
              value={msgText}
              onChange={(e) => setMsgText(e.target.value)}
            />
            <select
              className="h-9 w-full rounded-md border border-border bg-card px-3 text-sm"
              value={msgMediaId}
              onChange={(e) => setMsgMediaId(e.target.value)}
            >
              <option value="">{t("attachMediaOpt")}</option>
              {mediaAssets?.map((a) => (
                <option key={a.id} value={a.id}>{a.file_name} ({a.media_type})</option>
              ))}
            </select>
            <Button onClick={() => saveMessage.mutate()} disabled={!msgText || saveMessage.isPending}>
              {t("saveMessage")}
            </Button>

            <div className="pt-4 border-t border-border space-y-2">
              <h4 className="text-xs font-semibold uppercase text-muted-foreground">{t("currentMessages")}</h4>
              {loadingMsgs ? (
                <Skeleton className="h-24 w-full" />
              ) : (
                <div className="max-h-56 overflow-y-auto space-y-2">
                  {messages?.map((m) => (
                    <div
                      key={m.id}
                      className="flex items-center justify-between gap-2 rounded-md border border-border p-2 text-xs hover:bg-muted/50"
                    >
                      <div
                        className="min-w-0 flex-1 cursor-pointer"
                        onClick={() => {
                          setMsgKey(m.message_key);
                          setMsgLang(m.language);
                          setMsgText(m.content_text);
                        }}
                      >
                        <div className="font-semibold">{m.message_key} ({m.language.toUpperCase()})</div>
                        <div className="text-muted-foreground truncate">{m.content_text}</div>
                      </div>
                      <Button
                        size="icon"
                        variant="ghost"
                        aria-label={t("delete")}
                        onClick={() =>
                          setDeleteTarget({
                            kind: "message",
                            id: m.id,
                            label: `${m.message_key} (${m.language.toUpperCase()})`,
                          })
                        }
                      >
                        <Trash2 className="h-3.5 w-3.5 text-destructive" />
                      </Button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>{t("menuButtonsTitle")}</CardTitle>
            <CardDescription>{t("menuButtonsDesc")}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Input placeholder={t("enLabelPlaceholder")} value={labelEn} onChange={(e) => setLabelEn(e.target.value)} />
            <Input placeholder={t("amLabelPlaceholder")} value={labelAm} onChange={(e) => setLabelAm(e.target.value)} />
            <div className="flex gap-2">
              <select
                className="h-9 rounded-md border border-border bg-card px-3 text-sm"
                value={actionType}
                onChange={(e) => setActionType(e.target.value)}
              >
                <option value="url">URL</option>
                <option value="web_app">Web App</option>
                <option value="command">Command</option>
              </select>
              <Input placeholder="https://..." value={actionValue} onChange={(e) => setActionValue(e.target.value)} />
            </div>
            <Button onClick={() => addMenu.mutate()} disabled={!labelEn || !labelAm || addMenu.isPending}>
              {t("addButton")}
            </Button>

            <div className="pt-4 border-t border-border space-y-2 max-h-64 overflow-y-auto">
              {menus?.map((item) => (
                <div key={item.id} className="flex items-center justify-between gap-2 rounded-md border border-border p-2 text-xs">
                  <div className="min-w-0 flex-1">
                    <div className="font-semibold truncate">{item.label_en} / {item.label_am}</div>
                    <div className="text-muted-foreground truncate">{item.menu_location} • {item.action_type}: {item.action_value}</div>
                  </div>
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label={t("delete")}
                    onClick={() =>
                      setDeleteTarget({
                        kind: "menu",
                        id: item.id,
                        label: item.label_en,
                      })
                    }
                  >
                    <Trash2 className="h-3.5 w-3.5 text-destructive" />
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      <ConfirmDialog
        open={!!deleteTarget}
        title={deleteTarget?.kind === "message" ? t("deleteMsgTitle") : t("deleteBtnTitle")}
        description={`${deleteTarget?.label} — ${t("deleteContentConfirm")}`}
        confirmLabel={t("delete")}
        destructive
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => deleteTarget && deleteMutation.mutate(deleteTarget)}
      />
    </div>
  );
}
