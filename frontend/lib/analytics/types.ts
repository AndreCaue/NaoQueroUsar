export type AnalyticsConsentStatus = "granted" | "denied";

export const CONSENT_STORAGE_KEY = "nqu_cookie_consent";

export interface StoredConsent {
  analytics: AnalyticsConsentStatus;
  updatedAt: string;
}

export interface AnalyticsConsent {
  analytics_storage: AnalyticsConsentStatus;
  ad_storage: AnalyticsConsentStatus;
  ad_user_data: AnalyticsConsentStatus;
  ad_personalization: AnalyticsConsentStatus;
}

export type AnalyticsParamValue = string | number | boolean;

export type AnalyticsEventParams = Record<string, AnalyticsParamValue | undefined>;

export interface PageViewParams {
  page_path: string;
  page_title?: string;
  page_location?: string;
  page_referrer?: string;
}

export interface JobViewParams {
  job_id: string;
  job_title: string;
  company?: string;
  city: string;
  source_type?: string;
}

export interface JobSearchParams {
  search_term: string;
  city_filter?: string;
  results_count?: number;
}

export interface FilterAppliedParams {
  filter_type: string;
  filter_value: string;
}

export interface JobApplyClickParams {
  job_id: string;
  channel: "whatsapp" | "email" | "url" | "other";
  target_domain?: string;
}

export interface ContactClickParams {
  job_id: string;
  channel: "whatsapp" | "email";
}

export interface SearchNoResultsParams {
  search_term: string;
  city_filter?: string;
}

export interface ChatbotOpenParams {
  trigger_location?: string;
}

export interface ChatbotMessageSentParams {
  message_length: number;
  turn_number: number;
  has_active_filters: boolean;
  action_type: "new_message" | "retry" | "load_more" | "apply_criteria";
}

export interface ChatbotResultsReturnedParams {
  results_count: number;
  exact_count: number;
  approximate_count: number;
  response_time_ms: number;
}

export interface ChatbotJobClickParams {
  job_id: string;
  job_title?: string;
  city?: string;
  match_bucket?: "exact" | "approximate" | "alternative";
}

export interface ChatbotNoResultsParams {
  has_relaxations: boolean;
  has_alternatives: boolean;
}

export interface ChatbotErrorParams {
  error_code: string;
  stage: "request" | "parsing" | "network";
  response_time_ms: number;
}

export interface ChatbotApplyToBoardParams {
  applied_filters_count: number;
}

export interface AnalyticsEventMap {
  page_view: PageViewParams;
  job_view: JobViewParams;
  job_search: JobSearchParams;
  filter_applied: FilterAppliedParams;
  job_apply_click: JobApplyClickParams;
  whatsapp_click: ContactClickParams;
  email_click: ContactClickParams;
  search_no_results: SearchNoResultsParams;
  chatbot_open: ChatbotOpenParams;
  chatbot_message_sent: ChatbotMessageSentParams;
  chatbot_results_returned: ChatbotResultsReturnedParams;
  chatbot_job_click: ChatbotJobClickParams;
  chatbot_no_results: ChatbotNoResultsParams;
  chatbot_error: ChatbotErrorParams;
  chatbot_apply_to_board: ChatbotApplyToBoardParams;
}

export type AnalyticsEventName = keyof AnalyticsEventMap;
