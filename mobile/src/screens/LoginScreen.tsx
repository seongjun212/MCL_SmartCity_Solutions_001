import { useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { login } from "../api/client";

type Props = {
  notice?: string;
  onLogin: (token: string, remember: boolean) => Promise<void>;
  onSignup: () => void;
};

export function LoginScreen({ notice, onLogin, onSignup }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setLoading(true);
    setError("");
    try {
      const result = await login(email, password);
      await onLogin(result.access_token, remember);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "로그인에 실패했습니다.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.brand}>아이키움</Text>
      <Text style={styles.title}>보호자 로그인</Text>
      {notice ? <Text style={styles.notice}>{notice}</Text> : null}
      <TextInput
        autoCapitalize="none"
        keyboardType="email-address"
        placeholder="이메일"
        style={styles.input}
        value={email}
        onChangeText={setEmail}
      />
      <TextInput
        placeholder="비밀번호"
        secureTextEntry
        style={styles.input}
        value={password}
        onChangeText={setPassword}
      />
      <Pressable style={styles.checkRow} onPress={() => setRemember((value) => !value)}>
        <View style={[styles.checkbox, remember && styles.checkboxSelected]}>
          {remember ? <Text style={styles.checkmark}>✓</Text> : null}
        </View>
        <Text>로그인 유지</Text>
      </Pressable>
      {error ? <Text style={styles.error}>{error}</Text> : null}
      <Pressable disabled={loading} style={styles.primaryButton} onPress={submit}>
        {loading ? <ActivityIndicator color="#fff" /> : <Text style={styles.primaryText}>로그인</Text>}
      </Pressable>
      <Pressable onPress={onSignup}><Text style={styles.link}>처음이신가요? 회원가입</Text></Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, justifyContent: "center", padding: 24, backgroundColor: "#f7fbf6" },
  brand: { color: "#287a45", fontSize: 18, fontWeight: "700", marginBottom: 8 },
  title: { fontSize: 28, fontWeight: "800", marginBottom: 24 },
  notice: { color: "#287a45", marginBottom: 12 },
  input: { backgroundColor: "#fff", borderColor: "#cdd8cf", borderWidth: 1, borderRadius: 12, padding: 14, marginBottom: 12 },
  checkRow: { flexDirection: "row", alignItems: "center", gap: 8, marginVertical: 8 },
  checkbox: { width: 22, height: 22, borderWidth: 1, borderColor: "#66806c", borderRadius: 5, alignItems: "center", justifyContent: "center" },
  checkboxSelected: { backgroundColor: "#287a45" },
  checkmark: { color: "white", fontWeight: "800" },
  error: { color: "#b42318", marginVertical: 8 },
  primaryButton: { backgroundColor: "#287a45", borderRadius: 12, alignItems: "center", padding: 15, marginTop: 10 },
  primaryText: { color: "#fff", fontSize: 16, fontWeight: "700" },
  link: { color: "#245f94", textAlign: "center", marginTop: 20 },
});
