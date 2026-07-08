import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { getChildRecommendations } from "../api/client";
import type { Child, RecommendationItem, Recommendations } from "../types";

type Props = {
  token: string;
  child: Child;
  onOpenItem: (item: RecommendationItem) => void;
  onLogout: () => void;
};

const statusLabel = { open: "신청 가능", upcoming: "신청 예정", closed: "마감" };

export function MainScreen({ token, child, onOpenItem, onLogout }: Props) {
  const [data, setData] = useState<Recommendations | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getChildRecommendations(token, child.id).then(setData).catch((reason) =>
      setError(reason instanceof Error ? reason.message : "추천 목록을 불러오지 못했습니다."),
    );
  }, [child.id, token]);

  const currentChild = data?.child;
  return (
    <ScrollView contentContainerStyle={styles.container}>
      <View style={styles.header}>
        <Text style={styles.brand}>아이키움</Text>
        <Pressable onPress={onLogout}><Text style={styles.logout}>로그아웃</Text></Pressable>
      </View>
      <View style={styles.childCard}>
        <View style={styles.avatar}><Text style={styles.avatarText}>아이</Text></View>
        <View style={styles.childInfo}>
          <Text style={styles.nickname}>{currentChild?.nickname ?? child.nickname}</Text>
          <Text style={styles.age}>{currentChild?.display_text ?? "나이 계산 중"}</Text>
          <Text style={styles.meta}>거주지  {currentChild?.region ?? child.region ?? "미입력"}</Text>
          <Text style={styles.meta}>출생일  {currentChild?.birth_date ?? child.birth_date}</Text>
        </View>
      </View>
      <Text style={styles.sectionTitle}>현재 신청 가능한 서비스</Text>
      <Text style={styles.sectionDescription}>승인된 신청 가능·예정 복지와 지역 프로그램입니다.</Text>
      {!data && !error ? <ActivityIndicator color="#287a45" style={{ marginTop: 24 }} /> : null}
      {error ? <Text style={styles.error}>{error}</Text> : null}
      {data?.items.length === 0 ? <Text style={styles.empty}>현재 조건에 맞는 항목이 없습니다.</Text> : null}
      {data?.items.map((item) => (
        <Pressable key={`${item.item_type}-${item.id}`} style={styles.itemCard} onPress={() => onOpenItem(item)}>
          <View style={styles.itemTop}>
            <Text style={styles.itemType}>{item.item_type === "welfare" ? "복지서비스" : "지역 프로그램"}</Text>
            <Text style={[styles.status, item.application_status === "upcoming" && styles.upcoming]}>{statusLabel[item.application_status]}</Text>
          </View>
          <Text style={styles.itemTitle}>{item.title}</Text>
          <Text style={styles.provider}>{item.provider}</Text>
          <Text style={styles.summary}>{item.summary}</Text>
          <Text style={styles.period}>{item.application_start} ~ {item.application_end}</Text>
        </Pressable>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 20, paddingTop: 54, backgroundColor: "#f5f8f4", flexGrow: 1 },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 18 },
  brand: { fontSize: 22, color: "#287a45", fontWeight: "800" },
  logout: { color: "#58635b" },
  childCard: { flexDirection: "row", backgroundColor: "#fff", borderRadius: 18, padding: 18, gap: 16, shadowColor: "#17261b", shadowOpacity: 0.08, shadowRadius: 12, elevation: 2 },
  avatar: { width: 92, height: 112, borderRadius: 16, backgroundColor: "#dcefe1", alignItems: "center", justifyContent: "center" },
  avatarText: { color: "#287a45", fontWeight: "800", fontSize: 18 },
  childInfo: { flex: 1, justifyContent: "center" },
  nickname: { fontSize: 21, fontWeight: "800" },
  age: { fontSize: 16, color: "#287a45", fontWeight: "700", marginVertical: 7 },
  meta: { color: "#566059", marginTop: 3 },
  sectionTitle: { fontSize: 22, fontWeight: "800", marginTop: 30 },
  sectionDescription: { color: "#657068", marginTop: 6, marginBottom: 12 },
  itemCard: { backgroundColor: "#fff", borderRadius: 16, padding: 17, marginTop: 12, borderWidth: 1, borderColor: "#e2e8e3" },
  itemTop: { flexDirection: "row", justifyContent: "space-between" },
  itemType: { color: "#287a45", fontWeight: "700" },
  status: { backgroundColor: "#dcefe1", color: "#205f37", paddingHorizontal: 9, paddingVertical: 4, borderRadius: 12, overflow: "hidden" },
  upcoming: { backgroundColor: "#fff1cc", color: "#755800" },
  itemTitle: { fontSize: 18, fontWeight: "800", marginTop: 10 },
  provider: { color: "#58635b", marginTop: 5 },
  summary: { lineHeight: 20, marginTop: 10 },
  period: { color: "#657068", marginTop: 10, fontSize: 13 },
  error: { color: "#b42318", marginTop: 20 },
  empty: { color: "#657068", textAlign: "center", marginTop: 30 },
});
