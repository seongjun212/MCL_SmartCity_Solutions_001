export type HouseholdCondition =
  | "multi_child"
  | "single_parent"
  | "dual_income"
  | "multicultural"
  | "low_income"
  | "veteran";

export type Child = {
  id: number;
  nickname: string;
  birth_date: string;
  region: string | null;
  age_days: number;
  age_months: number;
  age_years: number;
  household_conditions: string[];
  created_at: string;
};

export type Me = {
  id: number;
  email: string;
  display_name: string;
  children: Child[];
};

export type RecommendationItem = {
  item_type: "welfare" | "local_program";
  id: number;
  title: string;
  provider: string;
  application_status: "open" | "upcoming" | "closed";
  application_start: string;
  application_end: string;
  summary: string;
};

export type Recommendations = {
  child: Pick<Child, "id" | "nickname" | "birth_date" | "region" | "age_days" | "age_months" | "age_years"> & {
    display_text: string;
  };
  items: RecommendationItem[];
};

export type RecommendationItemDetail = {
  item_type: "welfare" | "local_program";
  id: number;
  title: string;
  provider: string;
  application_status: "open" | "upcoming" | "closed";
  application_start: string;
  application_end: string;
  description: string;
  region: string;
  min_age_months: number;
  max_age_months: number;
  target_description: string | null;
  household_conditions: string[];
  official_url: string | null;
  contact_phone: string | null;
  review_status: string;
  is_active: boolean;
};
