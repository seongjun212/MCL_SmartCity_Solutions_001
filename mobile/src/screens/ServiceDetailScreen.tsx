import { useEffect, useState } from "react";
import { ActivityIndicator, Linking, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { getRecommendationItemDetail } from "../api/client";
import type { RecommendationItem, RecommendationItemDetail } from "../types";

type Props = { item: RecommendationItem; onBack: () => void };

export function ServiceDetailScreen({ item, onBack }: Props) {
  const [detail, setDetail] = useState<RecommendationItemDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getRecommendationItemDetail(item.item_type, item.id).then(setDetail).catch((reason) =>
      setError(reason instanceof Error ? reason.message : "상세 정보를 불러오지 못했습니다."),
    );
  }, [item.id, item.item_type]);

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Pressable onPress={onBack}><Text style={styles.back}>‹ 목록으로</Text></Pressable>
      {!detail && !error ? <ActivityIndicator color="#287a45" /> : null}
      {error ? <Text style={styles.error}>{error}</Text> : null}
      {detail ? (
        <>
          <Text style={styles.type}>{detail.item_type === "welfare" ? "복지서비스" : "지역 프로그램"}</Text>
          <Text style={styles.title}>{detail.title}</Text>
          <Text style={styles.provider}>{detail.provider} · {detail.region}</Text>
          <Section title="기본 내용" value={detail.description} />
          <Section title="지원 대상/조건" value={detail.target_description ?? `${detail.min_age_months}~${detail.max_age_months}개월 · ${detail.household_conditions.join(", ") || "조건 없음"}`} />
          <Section title="신청 기간" value={`${detail.application_start} ~ ${detail.application_end}`} />
          <Section title="신청 상태" value={detail.application_status} />
          <Section title="문의 연락처" value={detail.contact_phone ?? "등록된 연락처가 없습니다."} />
          {detail.official_url ? (
            <Pressable style={styles.linkButton} onPress={() => Linking.openURL(detail.official_url!)}>
              <Text style={styles.linkText}>신청 링크 또는 상세 정보 열기</Text>
            </Pressable>
          ) : <Text style={styles.muted}>등록된 상세 링크가 없습니다.</Text>}
        </>
      ) : null}
    </ScrollView>
  );
}

function Section({ title, value }: { title: string; value: string }) {
  return <View style={styles.section}><Text style={styles.sectionTitle}>{title}</Text><Text style={styles.value}>{value}</Text></View>;
}

const styles = StyleSheet.create({
  container: { padding: 24, paddingTop: 54, backgroundColor: "#fff", flexGrow: 1 },
  back: { color: "#245f94", marginBottom: 24 },
  type: { color: "#287a45", fontWeight: "700" },
  title: { fontSize: 27, fontWeight: "800", marginTop: 8 },
  provider: { color: "#657068", marginTop: 10, marginBottom: 14 },
  section: { borderTopWidth: 1, borderTopColor: "#e6ebe7", paddingVertical: 16 },
  sectionTitle: { fontWeight: "800", marginBottom: 7 },
  value: { lineHeight: 22, color: "#313934" },
  linkButton: { backgroundColor: "#287a45", borderRadius: 12, padding: 15, alignItems: "center", marginTop: 12 },
  linkText: { color: "#fff", fontWeight: "700" },
  muted: { color: "#7a837d", marginTop: 12 },
  error: { color: "#b42318" },
});
