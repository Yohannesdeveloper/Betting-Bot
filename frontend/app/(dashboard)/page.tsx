"use client";

import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { apiFetch } from "@/lib/api";
import type { AnalyticsOverview } from "@/types";

const COLORS = ["#0ea5e9", "#10b981"];

export default function OverviewPage() {
  const { t } = useDashboardLanguage();
  const { data: overview, isLoading } = useQuery({
    queryKey: ["analytics-overview"],
    queryFn: () => apiFetch<AnalyticsOverview>("/api/v1/analytics/overview"),
  });

  const { data: growth } = useQuery({
    queryKey: ["analytics-growth"],
    queryFn: () => apiFetch<{ date: string; new_users: number }[]>("/api/v1/analytics/growth?days=30"),
  });

  const m = overview?.internal_metrics;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{t("overviewTitle")}</h1>
          <p className="text-sm text-muted-foreground">
            {t("overviewSubtitle")}
          </p>
        </div>
        <Badge variant="success">
          {t("systemStatus")}: {overview?.system_health.database || "checking..."}
        </Badge>
      </div>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-28 w-full" />
          ))}
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard title={t("totalUsers")} value={m?.total_registered_users ?? 0} sub={`+${m?.new_users_today ?? 0} today`} />
          <StatCard title={t("activeSubs")} value={m?.active_subscriptions ?? 0} sub={`${m?.unsubscribed_users ?? 0} unsubscribed`} />
          <StatCard title={t("activeUsers")} value={`${m?.daily_active_users ?? 0} / ${m?.monthly_active_users ?? 0}`} sub="Internal bot interactions" />
          <StatCard title={t("deliveries")} value={m?.successful_deliveries ?? 0} sub={`${m?.failed_deliveries ?? 0} failed of ${m?.messages_sent ?? 0}`} />
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>{t("userGrowth")}</CardTitle>
            <CardDescription>{t("userGrowthSub")}</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={growth || []}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="date" fontSize={12} />
                <YAxis fontSize={12} allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="new_users" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>{t("langDist")}</CardTitle>
            <CardDescription>{t("langDistSub")}</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={m?.language_distribution || []}
                  dataKey="count"
                  nameKey="language"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label
                >
                  {(m?.language_distribution || []).map((_, idx) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("extTitle")}</CardTitle>
          <CardDescription>{t("extSub")}</CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between flex-wrap gap-2">
          <p className="text-sm text-muted-foreground">
            {overview?.external_verified_metrics.note ||
              "External conversion metrics remain pending until official API documentation and compliance safeguards are verified."}
          </p>
          <Badge variant="warning">{t("pendingVerification")}</Badge>
        </CardContent>
      </Card>
    </div>
  );
}

function StatCard({ title, value, sub }: { title: string; value: number | string; sub: string }) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardDescription>{title}</CardDescription>
        <CardTitle className="text-2xl">{value}</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-xs text-muted-foreground">{sub}</p>
      </CardContent>
    </Card>
  );
}
