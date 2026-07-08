import type {
  Me,
  RecommendationItemDetail,
  Recommendations,
  HouseholdCondition,
} from "../types";
import { API_BASE_URL } from "./config";

type ChildInput = {
  nickname: string;
  birth_date: string;
  region: string;
  household_conditions: HouseholdCondition[];
};

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `요청에 실패했습니다 (${response.status})`);
  }
  return response.json() as Promise<T>;
}

const bearer = (token: string) => ({ Authorization: `Bearer ${token}` });

export function signup(input: {
  email: string;
  password: string;
  display_name: string;
  child: ChildInput;
}) {
  return request<{ user_id: number; child_id: number }>("/auth/signup", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function login(email: string, password: string) {
  return request<{ access_token: string }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function logout(token: string) {
  return request<{ message: string }>("/auth/logout", {
    method: "POST",
    headers: bearer(token),
  });
}

export function getMe(token: string) {
  return request<Me>("/me", { headers: bearer(token) });
}

export function getChildRecommendations(token: string, childId: number) {
  return request<Recommendations>(`/children/${childId}/recommendations`, {
    headers: bearer(token),
  });
}

export function getRecommendationItemDetail(
  itemType: RecommendationItemDetail["item_type"],
  itemId: number,
) {
  return request<RecommendationItemDetail>(
    `/recommendation-items/${itemType}/${itemId}`,
  );
}
