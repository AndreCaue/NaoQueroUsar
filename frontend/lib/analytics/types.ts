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
  has_filters?: boolean;
}

export interface ChatbotResultsReturnedParams {
  results_count: number;
}

export interface ChatbotJobClickParams {
  job_id: string;
  job_title?: string;
}

export interface ChatbotNoResultsParams {
  query_context?: string;
}

export interface ChatbotErrorParams {
  error_code?: string;
  stage?: string;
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
}

export type AnalyticsEventName = keyof AnalyticsEventMap;
