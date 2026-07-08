import { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

import { signup } from "../api/client";
import type { HouseholdCondition } from "../types";

const CONDITIONS: Array<{ value: HouseholdCondition; label: string }> = [
  { value: "multi_child", label: "다자녀" },
  { value: "single_parent", label: "한부모" },
  { value: "dual_income", label: "맞벌이" },
  { value: "multicultural", label: "다문화" },
  { value: "low_income", label: "저소득" },
  { value: "veteran", label: "국가유공자" },
];

type Props = { onComplete: () => void; onBack: () => void };

export function SignupScreen({ onComplete, onBack }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [nickname, setNickname] = useState("");
  const [birthDate, setBirthDate] = useState("");
  const [region, setRegion] = useState("횡성군");
  const [conditions, setConditions] = useState<HouseholdCondition[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const toggle = (condition: HouseholdCondition) => setConditions((current) =>
    current.includes(condition) ? current.filter((item) => item !== condition) : [...current, condition],
  );

  const submit = async () => {
    setLoading(true);
    setError("");
    try {
      await signup({
        email,
        password,
        display_name: displayName,
        child: { nickname, birth_date: birthDate, region, household_conditions: conditions },
      });
      onComplete();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "회원가입에 실패했습니다.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Pressable onPress={onBack}><Text style={styles.back}>‹ 로그인으로</Text></Pressable>
      <Text style={styles.title}>보호자와 자녀 등록</Text>
      <Text style={styles.guide}>조건은 증빙 없는 자가 선택 정보이며 추천 참고용으로만 사용됩니다.</Text>
      {[
        ["이메일", email, setEmail], ["비밀번호 (8자 이상)", password, setPassword],
        ["보호자 표시 이름", displayName, setDisplayName], ["자녀 별명", nickname, setNickname],
        ["출생일 (YYYY-MM-DD)", birthDate, setBirthDate], ["거주지", region, setRegion],
      ].map(([placeholder, value, setter]) => (
        <TextInput
          key={placeholder as string}
          placeholder={placeholder as string}
          style={styles.input}
          value={value as string}
          secureTextEntry={placeholder === "비밀번호 (8자 이상)"}
          autoCapitalize={placeholder === "이메일" ? "none" : "sentences"}
          onChangeText={setter as (text: string) => void}
        />
      ))}
      <Text style={styles.sectionTitle}>상황 정보</Text>
      <View style={styles.conditionGrid}>
        {CONDITIONS.map(({ value, label }) => {
          const selected = conditions.includes(value);
          return (
            <Pressable key={value} style={[styles.condition, selected && styles.conditionSelected]} onPress={() => toggle(value)}>
              <Text style={selected && styles.conditionTextSelected}>{selected ? "✓ " : ""}{label}</Text>
            </Pressable>
          );
        })}
      </View>
      {error ? <Text style={styles.error}>{error}</Text> : null}
      <Pressable disabled={loading} style={styles.button} onPress={submit}>
        <Text style={styles.buttonText}>{loading ? "처리 중..." : "회원가입"}</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 24, paddingTop: 54, backgroundColor: "#f7fbf6", flexGrow: 1 },
  back: { color: "#245f94", marginBottom: 18 },
  title: { fontSize: 26, fontWeight: "800", marginBottom: 8 },
  guide: { color: "#58635b", lineHeight: 20, marginBottom: 20 },
  input: { backgroundColor: "#fff", borderWidth: 1, borderColor: "#cdd8cf", borderRadius: 12, padding: 14, marginBottom: 10 },
  sectionTitle: { fontSize: 17, fontWeight: "700", marginVertical: 12 },
  conditionGrid: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  condition: { borderWidth: 1, borderColor: "#aab8ad", borderRadius: 20, paddingVertical: 9, paddingHorizontal: 13, backgroundColor: "#fff" },
  conditionSelected: { backgroundColor: "#dcefe1", borderColor: "#287a45" },
  conditionTextSelected: { color: "#205f37", fontWeight: "700" },
  error: { color: "#b42318", marginTop: 14 },
  button: { backgroundColor: "#287a45", borderRadius: 12, alignItems: "center", padding: 15, marginTop: 22 },
  buttonText: { color: "#fff", fontWeight: "700", fontSize: 16 },
});
