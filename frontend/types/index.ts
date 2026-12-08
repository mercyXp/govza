export interface PublicStatus {
  app_name: string;
  voice_line_configured: boolean;
  phone_number: string | null;
  supported_languages: string[];
  planned_languages: string[];
  disclaimer: string;
}

export interface Institution {
  id: string;
  code: string;
  name: string;
  short_name: string;
  description: string | null;
  official_website: string | null;
  contact_phone: string | null;
  contact_email: string | null;
  headquarters_address?: string | null;
  is_active?: boolean;
}

export interface PublicServiceSummary {
  id: string;
  slug: string;
  name: string;
  category: string;
  institution: {
    code: string;
    name: string;
  };
  description: string;
  plain_language_summary: string | null;
  estimated_processing_time: string | null;
  official_website: string | null;
  verification_status: string;
  last_verified_at: string | null;
  fees_summary: {
    fee_name: string;
    display_text: string;
    verification_status: string;
  }[];
}

export interface ServiceDetail extends PublicServiceSummary {
  eligibility: string | null;
  procedure_summary: string | null;
  official_application_link: string | null;
  contact_information: string | null;
  notes_and_limitations: string | null;
  requirements: {
    id: string;
    step_number: number;
    title: string;
    description: string;
    is_mandatory: boolean;
    applies_to: string | null;
    source_url: string | null;
  }[];
  documents: {
    id: string;
    document_name: string;
    description: string | null;
    is_mandatory: boolean;
    applicable_condition: string | null;
  }[];
  fees: {
    id: string;
    fee_name: string;
    fee_category: string;
    amount: string | null;
    currency: string;
    is_variable: boolean;
    fee_notes: string | null;
    verification_status: string;
    source_url: string | null;
    last_verified_at: string | null;
  }[];
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  role: "super_admin" | "admin" | "support_agent";
  is_active: boolean;
  last_login_at: string | null;
}

export interface OverviewResponse {
  kpis: {
    total_calls: number;
    successful_conversations: number;
    calls_today: number;
    avg_call_duration_seconds: number;
    services_requested: number;
    sms_messages_sent: number;
    unresolved_cases: number;
    agent_success_rate_pct: number;
  };
  charts: {
    calls_over_time: { date: string; calls: number }[];
    most_requested_services: { service: string; requests: number }[];
  };
  recent_conversations: {
    id: string;
    call_id: string;
    from_number_masked: string;
    status: string;
    is_simulated: boolean;
    intent: string | null;
    started_at: string;
  }[];
  recent_cases: {
    id: string;
    case_number: string;
    issue_category: string;
    priority: string;
    status: string;
    created_at: string;
  }[];
  integrations: {
    twilio_voice_configured: boolean;
    twilio_sms_configured: boolean;
    ai_configured: boolean;
    database_connected: boolean;
  };
}
