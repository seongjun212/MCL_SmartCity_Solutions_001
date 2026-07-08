import { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";

import { getMe, logout } from "./src/api/client";
import { tokenStorage } from "./src/auth/tokenStorage";
import { LoginScreen } from "./src/screens/LoginScreen";
import { MainScreen } from "./src/screens/MainScreen";
import { ServiceDetailScreen } from "./src/screens/ServiceDetailScreen";
import { SignupScreen } from "./src/screens/SignupScreen";
import type { Me, RecommendationItem } from "./src/types";

type Screen = "loading" | "login" | "signup" | "main" | "detail";

export default function App() {
  const [screen, setScreen] = useState<Screen>("loading");
  const [token, setToken] = useState<string | null>(null);
  const [me, setMe] = useState<Me | null>(null);
  const [selectedItem, setSelectedItem] = useState<RecommendationItem | null>(null);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const restoreSession = async () => {
      try {
        const storedToken = await tokenStorage.load();
        if (!storedToken) {
          setScreen("login");
          return;
        }

        const currentUser = await getMe(storedToken);
        setToken(storedToken);
        setMe(currentUser);
        setScreen("main");
      } catch {
        await tokenStorage.clear().catch(() => undefined);
        setToken(null);
        setMe(null);
        setScreen("login");
      }
    };

    void restoreSession();
  }, []);

  const handleLogin = async (accessToken: string, remember: boolean) => {
    const currentUser = await getMe(accessToken);
    if (remember) await tokenStorage.save(accessToken);
    else await tokenStorage.clear();
    setToken(accessToken);
    setMe(currentUser);
    setNotice("");
    setScreen("main");
  };

  const handleLogout = async () => {
    if (token) await logout(token).catch(() => undefined);
    await tokenStorage.clear();
    setToken(null);
    setMe(null);
    setScreen("login");
  };

  if (screen === "loading") return <View style={styles.loading}><ActivityIndicator color="#287a45" /></View>;
  if (screen === "signup") return <SignupScreen onBack={() => setScreen("login")} onComplete={() => { setNotice("회원가입이 완료되었습니다. 로그인해 주세요."); setScreen("login"); }} />;
  if (screen === "main" && token && me?.children[0]) return <MainScreen token={token} child={me.children[0]} onLogout={handleLogout} onOpenItem={(item) => { setSelectedItem(item); setScreen("detail"); }} />;
  if (screen === "detail" && selectedItem) return <ServiceDetailScreen item={selectedItem} onBack={() => setScreen("main")} />;
  return <LoginScreen notice={notice} onLogin={handleLogin} onSignup={() => setScreen("signup")} />;
}

const styles = StyleSheet.create({ loading: { flex: 1, alignItems: "center", justifyContent: "center" } });
