<script setup lang="ts">
import { computed, ref } from "vue";
import { Badge, Button, call, Dialog, Progress, toast } from "frappe-ui";
import DialogBody from "../../../components/DialogBody.vue";
import { GOOD_MATCH } from "../../../data/candidates";
import { plural } from "../../../data/format";
import { showError } from "../../../data/notify";
import {
	AI_LABEL,
	AI_PROVIDER,
	matchLevel,
	matchRequirements,
	type Candidate,
} from "../utils/api";

const props = defineProps<{ candidate: Candidate }>();
const open = defineModel<boolean>("open", { required: true });

const match = computed(() => props.candidate.match);
const level = computed(() => matchLevel(match.value.score));
const requirements = computed(() => matchRequirements(match.value));
const found = computed(() => requirements.value.matched.length);
const asked = computed(() => found.value + requirements.value.missing.length);
const otherSkills = computed(() => {
	const matched = new Set(
		match.value.providers
			.flatMap((result) => result.matched ?? [])
			.map((skill) => skill.toLowerCase())
	);
	return props.candidate.skills.filter((skill) => !matched.has(skill.toLowerCase()));
});

const reading = ref(false);
async function readAgain() {
	reading.value = true;
	try {
		await call("next_hire.resume.refresh", { name: props.candidate.name });
		toast.success("Reading the resume again. The match updates in a minute.");
	} catch (error) {
		showError(error, "Could not read the resume again");
	} finally {
		reading.value = false;
	}
}
</script>

<template>
	<Dialog v-model:open="open" title="Skills and match" size="xl">
		<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			{{ candidate.applicant_name
			}}<template v-if="candidate.job"> for {{ candidate.job.title }}</template>
		</Dialog.Description>
		<DialogBody>
			<div class="flex flex-col gap-5">
				<section
					v-if="match.score != null"
					class="flex flex-col gap-3 rounded-4 border border-outline-gray-1 p-4"
				>
					<div class="flex flex-wrap items-baseline justify-between gap-2">
						<span class="flex items-baseline gap-2">
							<span class="text-3xl font-semibold tabular-nums text-ink-gray-9"
								>{{ Math.round(match.score) }}%</span
							>
							<Badge :theme="level.theme" :label="level.label" />
						</span>
						<span v-if="asked" class="text-sm text-ink-gray-6">
							Meets {{ found }} of {{ plural(asked, "requirement") }}
						</span>
					</div>
					<Progress :value="match.score" size="md" />
				</section>
				<p v-else-if="candidate.skills.length" class="text-p-base text-ink-gray-6">
					No match score yet: the job has no required skills to compare the resume with.
					Add them in the job's Edit job form.
				</p>
				<p v-else class="text-p-base text-ink-gray-6">
					No skills found yet. Skills come from the attached resume once it is read.
				</p>

				<section
					v-for="result in match.providers"
					:key="result.provider"
					class="flex flex-col gap-3"
				>
					<div class="flex items-center justify-between gap-2">
						<h3
							class="flex items-center gap-1.5 text-base font-medium text-ink-gray-9"
						>
							<span
								v-if="result.provider === AI_PROVIDER"
								class="lucide-sparkles size-4 text-ink-violet-7"
								aria-hidden="true"
							/>
							{{ result.provider === AI_PROVIDER ? AI_LABEL : result.label }}
						</h3>
						<span
							class="text-sm tabular-nums"
							:class="
								result.score >= GOOD_MATCH ? 'text-ink-green-7' : 'text-ink-gray-7'
							"
							>{{ Math.round(result.score) }}%<template
								v-if="match.providers.length > 1 && result.weight !== 1"
							>
								· weight {{ result.weight }}</template
							></span
						>
					</div>
					<p v-if="result.reason" class="text-p-base text-ink-gray-7">
						{{ result.reason }}
					</p>
					<div class="grid gap-4 sm:grid-cols-2">
						<div class="flex flex-col gap-2">
							<span class="text-sm text-ink-gray-6"
								>In the resume ({{ result.matched?.length ?? 0 }})</span
							>
							<span v-if="result.matched?.length" class="flex flex-wrap gap-1.5">
								<Badge
									v-for="item in result.matched"
									:key="item"
									theme="green"
									:label="item"
								>
									<template #prefix>
										<span class="lucide-check size-3" aria-hidden="true" />
									</template>
								</Badge>
							</span>
							<span v-else class="text-sm text-ink-gray-4">None</span>
						</div>
						<div class="flex flex-col gap-2">
							<span class="text-sm text-ink-gray-6"
								>Missing ({{ result.missing?.length ?? 0 }})</span
							>
							<span v-if="result.missing?.length" class="flex flex-wrap gap-1.5">
								<Badge
									v-for="item in result.missing"
									:key="item"
									theme="gray"
									:label="item"
									:title="`Not found in the resume: ${item}`"
								>
									<template #prefix>
										<span class="lucide-minus size-3" aria-hidden="true" />
									</template>
								</Badge>
							</span>
							<span v-else class="text-sm text-ink-gray-4">Nothing missing</span>
						</div>
					</div>
					<p v-if="result.provider === AI_PROVIDER" class="text-xs text-ink-gray-5">
						An AI suggestion. Check the resume before you decide.
					</p>
				</section>

				<section v-if="otherSkills.length" class="flex flex-col gap-2">
					<h3 class="text-base font-medium text-ink-gray-9">
						Other skills in the resume ({{ otherSkills.length }})
					</h3>
					<span class="flex flex-wrap gap-1.5">
						<Badge v-for="skill in otherSkills" :key="skill" :label="skill" />
					</span>
				</section>
			</div>
		</DialogBody>
		<template #actions>
			<div class="flex w-full flex-wrap items-center justify-end gap-2">
				<Button
					v-if="
						candidate.can_write &&
						(candidate.resume_attachment || candidate.resume_link)
					"
					icon-left="lucide-refresh-cw"
					label="Read resume again"
					:loading="reading"
					@click="readAgain"
				/>
				<Button variant="solid" label="Close" @click="open = false" />
			</div>
		</template>
	</Dialog>
</template>
