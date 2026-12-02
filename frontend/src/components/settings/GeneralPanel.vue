<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { MultiSelect, Select, SettingsRow, Switch, TextInput, TimePicker } from "frappe-ui";
import LinkCombobox from "../LinkCombobox.vue";
import SettingsField from "./SettingsField.vue";
import SettingsFooter from "./SettingsFooter.vue";
import SettingsPage from "./SettingsPage.vue";
import SettingsSection from "./SettingsSection.vue";
import {
	DocType,
	EMAIL_TEMPLATE,
	INTERVIEW_PIPELINE_TEMPLATE,
	INTERVIEW_STAGE,
	JobApplicantStatus,
	LinkDocType,
	StageEmailMode,
} from "../../constants";
import { saveSetting, type Settings, type SettingsValues } from "../../data/settings";

const props = defineProps<{ settings: Settings }>();
const emit = defineEmits<{ saved: [] }>();

type Reminders = {
	interview_enabled: boolean;
	interview_template: string | null;
	remind_before: string | null;
	feedback_enabled: boolean;
	feedback_template: string | null;
};
type Form = SettingsValues & Reminders;

const OUTGOING_ACCOUNTS = JSON.stringify([["enable_outgoing", "=", 1]]);

const DEFAULT_REMIND_BEFORE = "00:15:00";

const DEFAULT_DAY_START = "09:00";
const DEFAULT_DAY_END = "19:00";
const SLOT_INTERVALS = ["15", "30", "60"].map((value) => ({
	label: `${value} minutes`,
	value,
}));

function hhmm(value: string | null | undefined, fallback: string): string {
	if (!value) return fallback;
	const [hours, minutes = "00"] = value.split(":");
	return `${hours.padStart(2, "0")}:${minutes.padStart(2, "0")}`;
}

function minutesOf(value: string): number {
	const [hours, minutes] = value.split(":").map(Number);
	return hours * 60 + minutes;
}

function fromSettings(data: Settings): Form {
	const reminders = data.reminders;
	return {
		...data.settings,
		interview_day_start: hhmm(data.settings.interview_day_start, DEFAULT_DAY_START),
		interview_day_end: hhmm(data.settings.interview_day_end, DEFAULT_DAY_END),
		slot_interval: data.settings.slot_interval || "30",
		interview_enabled: Boolean(reminders?.interview_enabled),
		interview_template: reminders?.interview_template ?? null,
		remind_before: reminders?.remind_before ?? DEFAULT_REMIND_BEFORE,
		feedback_enabled: Boolean(reminders?.feedback_enabled),
		feedback_template: reminders?.feedback_template ?? null,
	};
}

function remindersOf(form: Form): Reminders {
	const {
		interview_enabled,
		interview_template,
		remind_before,
		feedback_enabled,
		feedback_template,
	} = form;
	return {
		interview_enabled,
		interview_template,
		remind_before,
		feedback_enabled,
		feedback_template,
	};
}

/** Select values cannot be empty, so "Keep the status" uses this one. */
const KEEP_STATUS = "__keep__";
const statusOptions = computed(() => [
	{ label: "Keep the status", value: KEEP_STATUS },
	...props.settings.applicant_statuses.map((status) => ({ label: status, value: status })),
]);

const ALWAYS_CLOSED: string[] = [JobApplicantStatus.ACCEPTED, JobApplicantStatus.REJECTED];
const closedOptions = computed(() =>
	props.settings.applicant_statuses.map((status) => ({
		label: status,
		value: status,
		disabled: ALWAYS_CLOSED.includes(status),
	}))
);

/** Empty text as null. */
function textOrNull(text: string | number | null | undefined): string | null {
	const value = String(text ?? "").trim();
	return value || null;
}

function pickerTime(value: string | null): string {
	return (value ?? DEFAULT_REMIND_BEFORE).slice(0, 5);
}

const form = ref<Form>(fromSettings(props.settings));
function reset() {
	form.value = fromSettings(props.settings);
}
watch(() => props.settings, reset);
const closedStatuses = computed({
	get: () =>
		[...new Set([...ALWAYS_CLOSED, ...(form.value.closed_statuses ?? "").split("\n")])].filter(
			Boolean
		),
	set: (statuses: (string | number)[]) =>
		(form.value.closed_statuses =
			[...new Set(statuses.map(String))]
				.filter((status) => !ALWAYS_CLOSED.includes(status))
				.join("\n") || null),
});

const saved = computed(() => JSON.stringify(fromSettings(props.settings)));
const changed = computed(() => JSON.stringify(form.value) !== saved.value);
const canWriteReminders = computed(() => Boolean(props.settings.reminders?.can_write));
const editable = computed(() => props.settings.can_write || canWriteReminders.value);
/** The scheduling day ends after it starts, with room for one start time. */
const hoursValid = computed(
	() =>
		minutesOf(form.value.interview_day_end ?? DEFAULT_DAY_END) -
			minutesOf(form.value.interview_day_start ?? DEFAULT_DAY_START) >=
		Number(form.value.slot_interval || 30)
);
/** HR Settings needs a template for a reminder that is on. */
const ready = computed(
	() =>
		hoursValid.value &&
		(!form.value.interview_enabled || Boolean(form.value.interview_template)) &&
		(!form.value.feedback_enabled || Boolean(form.value.feedback_template))
);

const saving = ref(false);

function wholeNumber(text: string | number | null | undefined): number | null {
	if (text === "" || text == null) return null;
	const value = Math.max(0, Math.floor(Number(text)));
	return Number.isFinite(value) ? value : null;
}

async function save() {
	saving.value = true;
	const before = fromSettings(props.settings);
	const values = form.value;
	try {
		const ok = await saveSetting("save_settings", {
			settings: props.settings.can_write
				? {
						fresh_days: values.fresh_days ?? 0,
						offer_expiry_days: values.offer_expiry_days,
						offer_reminder_template: values.offer_reminder_template,
						default_rejection_reason: values.default_rejection_reason,
						email_account: values.email_account,
						stage_email_mode: values.stage_email_mode || StageEmailMode.ASK,
						closed_statuses: values.closed_statuses,
						feedback_alerts: values.feedback_alerts ? 1 : 0,
						hiring_manager_role: values.hiring_manager_role,
						default_pipeline_template: values.default_pipeline_template,
						interview_day_start: `${
							values.interview_day_start ?? DEFAULT_DAY_START
						}:00`,
						interview_day_end: `${values.interview_day_end ?? DEFAULT_DAY_END}:00`,
						slot_interval: values.slot_interval || "30",
						candidate_interview_template: values.candidate_interview_template,
						booking_link_template: values.booking_link_template,
						assignment_stage: values.assignment_stage,
						assignment_status: values.assignment_stage
							? values.assignment_status
							: null,
						assignment_missed_reason: values.assignment_stage
							? values.assignment_missed_reason
							: null,
						careers_site_url: values.careers_site_url,
						careers_job_path: values.careers_job_path,
						referral_parameter: values.referral_parameter,
				  }
				: undefined,
			reminders:
				canWriteReminders.value &&
				JSON.stringify(remindersOf(values)) !== JSON.stringify(remindersOf(before))
					? remindersOf(values)
					: undefined,
		});
		if (ok) emit("saved");
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<SettingsPage title="General" description="How Next Hire counts, reminds and expires.">
		<SettingsSection title="Candidates">
			<div class="grid grid-cols-1 gap-x-4 sm:grid-cols-2 gap-y-3">
				<SettingsField
					label="New for (working days)"
					description="Applicants from the last this many working days, Monday to Friday, show as New. 1 means the last 24 hours, and Friday's applicants stay new until Monday. 0 turns New off."
				>
					<TextInput
						:model-value="form.fresh_days ?? ''"
						type="number"
						min="0"
						:disabled="!settings.can_write"
						@update:model-value="
							(text: string) => (form.fresh_days = wholeNumber(text))
						"
					/>
				</SettingsField>
				<SettingsField
					label="Stage emails"
					description="When a candidate moves to a stage with email templates. With Ask before sending, the person who moves the candidate chooses. The job's first stage always sends, because a candidate who applies on the website enters it with nobody to ask."
				>
					<Select
						:model-value="form.stage_email_mode || StageEmailMode.ASK"
						:options="Object.values(StageEmailMode)"
						:disabled="!settings.can_write"
						@update:model-value="
							(value) => (form.stage_email_mode = value ? String(value) : null)
						"
					/>
				</SettingsField>
				<SettingsField
					label="Closed statuses"
					description="The statuses that end a candidate's process. A candidate with one of them is left out of the active counts and lists, the overdue reminders and match scoring."
					class="sm:col-span-2"
				>
					<MultiSelect
						v-model="closedStatuses"
						:options="closedOptions"
						placeholder="Pick statuses"
						:disabled="!settings.can_write"
						class="w-full min-w-0"
					/>
				</SettingsField>
			</div>
		</SettingsSection>

		<SettingsSection title="Job offers">
			<div class="grid grid-cols-1 gap-x-4 sm:grid-cols-2 gap-y-3">
				<SettingsField
					label="Offer expiry (days)"
					description="Days an offer stays valid after its offer date. Leave empty for offers that do not expire."
				>
					<TextInput
						:model-value="form.offer_expiry_days ?? ''"
						type="number"
						min="0"
						:disabled="!settings.can_write"
						@update:model-value="
							(text: string) => (form.offer_expiry_days = wholeNumber(text))
						"
					/>
				</SettingsField>
				<SettingsField
					label="Offer reminder template"
					description="With a template, Offers in flight shows Nudge, which emails it to the candidate. It is rendered with the Job Offer."
				>
					<LinkCombobox
						v-model="form.offer_reminder_template"
						:doctype="EMAIL_TEMPLATE"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
			</div>
		</SettingsSection>

		<SettingsSection title="Email">
			<div class="grid grid-cols-1 gap-x-4 gap-y-3 sm:grid-cols-2">
				<SettingsField
					label="Outgoing email account"
					description="Every email Next Hire sends goes out from this account: stage emails, reminders, rejections, offers and emails written on the Candidate page, where it is the From to start with. Empty uses the site's default outgoing account."
				>
					<LinkCombobox
						v-model="form.email_account"
						:doctype="LinkDocType.EMAIL_ACCOUNT"
						:filters="OUTGOING_ACCOUNTS"
						placeholder="The site's default"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
			</div>
		</SettingsSection>

		<SettingsSection title="Rejections">
			<div class="grid grid-cols-1 gap-x-4 gap-y-3 sm:grid-cols-2">
				<SettingsField
					label="Default rejection reason"
					description="Reject starts with it, and you can change it there. A candidate rejected without a reason gets it: by an automated job, in Desk or by another app. Its email goes out when a reason has none."
				>
					<LinkCombobox
						v-model="form.default_rejection_reason"
						:doctype="DocType.REJECTION_REASON"
						placeholder="No default"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
			</div>
		</SettingsSection>

		<SettingsSection title="Interview scheduling">
			<div class="grid grid-cols-1 gap-x-4 gap-y-3 sm:grid-cols-2">
				<SettingsField
					label="Day starts"
					description="The first start time Schedule interview and Reschedule offer."
				>
					<TimePicker
						:model-value="form.interview_day_start ?? DEFAULT_DAY_START"
						:interval="30"
						:disabled="!settings.can_write"
						@update:model-value="
							(value: string) =>
								(form.interview_day_start = value
									? value.slice(0, 5)
									: DEFAULT_DAY_START)
						"
					/>
				</SettingsField>
				<SettingsField
					label="Day ends"
					:description="
						hoursValid
							? 'Interviews end by this time.'
							: 'Day ends must be after Day starts, by at least one gap.'
					"
				>
					<TimePicker
						:model-value="form.interview_day_end ?? DEFAULT_DAY_END"
						:interval="30"
						:disabled="!settings.can_write"
						@update:model-value="
							(value: string) =>
								(form.interview_day_end = value
									? value.slice(0, 5)
									: DEFAULT_DAY_END)
						"
					/>
				</SettingsField>
				<SettingsField
					label="Start times every"
					description="The gap between the start times offered."
				>
					<Select
						v-model="form.slot_interval"
						:options="SLOT_INTERVALS"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
				<SettingsField
					label="Candidate interview email"
					description="Sent to the candidate when an interview is scheduled, moved or cancelled, with a calendar file. Empty sends no email."
				>
					<LinkCombobox
						v-model="form.candidate_interview_template"
						:doctype="EMAIL_TEMPLATE"
						placeholder="No email"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
				<SettingsField
					label="Booking link email"
					description="Sent by Resend in Scheduling links, with the candidate's own booking link. Empty turns Resend off."
				>
					<LinkCombobox
						v-model="form.booking_link_template"
						:doctype="EMAIL_TEMPLATE"
						placeholder="No email"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
			</div>
		</SettingsSection>

		<SettingsSection title="Jobs">
			<div class="grid grid-cols-1 gap-x-4 sm:grid-cols-2 gap-y-3">
				<SettingsField
					label="Hiring manager role"
					description="The Hiring Manager picker on a job lists only users with this role. Empty lists every desk user."
				>
					<LinkCombobox
						v-model="form.hiring_manager_role"
						:doctype="LinkDocType.ROLE"
						placeholder="Every desk user"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
				<SettingsField
					label="Default pipeline template"
					description="A new job starts with the stages of this template. HR can pick another template, or change the stages, on the job."
				>
					<LinkCombobox
						v-model="form.default_pipeline_template"
						:doctype="INTERVIEW_PIPELINE_TEMPLATE"
						placeholder="No template"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
			</div>
		</SettingsSection>

		<SettingsSection
			title="Assignments"
			description="A job with an assignment has Days to Complete on its Assignment tab."
		>
			<div class="grid grid-cols-1 gap-x-4 sm:grid-cols-2 gap-y-3">
				<SettingsField
					label="Assignment stage"
					description="A candidate who enters this stage starts the job's assignment and gets a deadline: that day plus the job's Days to Complete."
				>
					<LinkCombobox
						v-model="form.assignment_stage"
						:doctype="INTERVIEW_STAGE"
						placeholder="No assignment stage"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
				<SettingsField
					v-if="form.assignment_stage"
					label="Status on entering it"
					description="The candidate's status while they work on the assignment, for example Waiting For Response."
				>
					<Select
						:model-value="form.assignment_status || KEEP_STATUS"
						:options="statusOptions"
						:disabled="!settings.can_write"
						@update:model-value="
							(value) =>
								(form.assignment_status =
									!value || value === KEEP_STATUS ? null : String(value))
						"
					/>
				</SettingsField>
				<SettingsField
					v-if="form.assignment_stage"
					label="Reject missed deadlines with"
					description="Every day at 4 AM, a candidate still in the assignment stage after their deadline, who sent no assignment links, is rejected with this reason and gets its email, else the default reason's. Empty uses the default rejection reason, with neither, nobody is rejected."
				>
					<LinkCombobox
						v-model="form.assignment_missed_reason"
						:doctype="DocType.REJECTION_REASON"
						:placeholder="form.default_rejection_reason || 'Do not reject'"
						:disabled="!settings.can_write"
					/>
				</SettingsField>
			</div>
		</SettingsSection>

		<SettingsSection
			title="Careers site"
			description="With a careers site, a job page links to its post there and makes referral links."
		>
			<div class="grid grid-cols-1 gap-x-4 sm:grid-cols-2 gap-y-3">
				<SettingsField
					label="Careers site URL"
					description="Where candidates see your jobs. Empty hides the careers links."
					class="sm:col-span-2"
				>
					<TextInput
						:model-value="form.careers_site_url ?? ''"
						type="url"
						placeholder="https://careers.example.com"
						:disabled="!settings.can_write"
						@update:model-value="
							(text: string) => (form.careers_site_url = textOrNull(text))
						"
					/>
				</SettingsField>
				<template v-if="form.careers_site_url">
					<SettingsField
						label="Job page path"
						description="Where a job's post is on the site. {name} is the job's ID, {route} its route."
					>
						<TextInput
							:model-value="form.careers_job_path ?? ''"
							placeholder="/job/{name}/"
							:disabled="!settings.can_write"
							@update:model-value="
								(text: string) => (form.careers_job_path = textOrNull(text))
							"
						/>
					</SettingsField>
					<SettingsField
						label="Referral parameter"
						description="A referral link adds this to the job's address, with the referring employee's ID. The careers site saves it as the applicant's Employee Referral."
					>
						<TextInput
							:model-value="form.referral_parameter ?? ''"
							placeholder="ref"
							:disabled="!settings.can_write"
							@update:model-value="
								(text: string) => (form.referral_parameter = textOrNull(text))
							"
						/>
					</SettingsField>
				</template>
			</div>
		</SettingsSection>

		<SettingsSection title="Reminders">
			<SettingsRow
				title="Feedback alerts"
				description="When the last interviewer of the panel submits feedback, the candidate's owner (else the job's hiring managers) gets one email with each recommendation, asking them to mark the interview Cleared or Rejected."
			>
				<Switch
					:model-value="Boolean(form.feedback_alerts)"
					:disabled="!settings.can_write"
					@update:model-value="(on: boolean) => (form.feedback_alerts = on ? 1 : 0)"
				/>
			</SettingsRow>
			<template v-if="settings.reminders">
				<SettingsRow
					title="Interview reminder"
					description="HRMS emails the template to the candidate and the interview panel before each pending interview."
				>
					<Switch v-model="form.interview_enabled" :disabled="!canWriteReminders" />
				</SettingsRow>
				<div
					v-if="form.interview_enabled"
					class="grid grid-cols-1 gap-x-4 sm:grid-cols-2 gap-y-3"
				>
					<SettingsField
						label="Interview reminder template"
						description="Required. It is rendered with the Interview."
					>
						<LinkCombobox
							v-model="form.interview_template"
							:doctype="EMAIL_TEMPLATE"
							:disabled="!canWriteReminders"
						/>
					</SettingsField>
					<SettingsField
						label="Remind before (hours:minutes)"
						description="How far ahead HRMS looks for interviews. HRMS compares only the interview date, so the email goes early on the interview day, or the evening before when this reaches past midnight."
					>
						<TimePicker
							:model-value="pickerTime(form.remind_before)"
							:interval="15"
							:disabled="!canWriteReminders"
							@update:model-value="
								(value: string) =>
									(form.remind_before = value ? `${value.slice(0, 5)}:00` : null)
							"
						/>
					</SettingsField>
				</div>
				<SettingsRow
					title="Feedback reminder"
					description="Interviewers who have not given feedback get the template an hour after a pending interview ends, then once a day for 5 days, until they submit or the interview is decided. For an interview marked Under Review, HRMS sends it once a day."
				>
					<Switch v-model="form.feedback_enabled" :disabled="!canWriteReminders" />
				</SettingsRow>
				<div class="grid grid-cols-1 gap-x-4 sm:grid-cols-2 gap-y-3">
					<SettingsField
						label="Feedback reminder template"
						description="Required for the feedback reminder. Remind (on Home, the candidate and the Calendar) emails it too. It can use the Interview's fields and {{ applicant_name }}, {{ job_title }}, {{ interview_date }}, {{ candidate_url }} and {{ feedback_url }}, which opens the Evaluate form."
					>
						<LinkCombobox
							v-model="form.feedback_template"
							:doctype="EMAIL_TEMPLATE"
							:disabled="!canWriteReminders"
						/>
					</SettingsField>
				</div>
			</template>
		</SettingsSection>
	</SettingsPage>
	<SettingsFooter
		:editable="editable"
		:changed="changed"
		:ready="ready"
		:saving="saving"
		@cancel="reset"
		@save="save"
	/>
</template>
