<script setup lang="ts">
import { computed, ref } from "vue";
import { Badge, Button, call, Dialog, Progress, toast } from "frappe-ui";
import DialogBody from "../../../components/DialogBody.vue";
import { GOOD_MATCH } from "../../../data/candidates";
import { plural } from "../../../data/format";
import { showError } from "../../../data/notify";
import { matchLevel, type Candidate } from "../utils/api";

// How the candidate's resume matches their job: the score, what each match provider
// found (the skills the job asks for that the resume has, and those it lacks), and the
// other skills in the resume. Opened from the profile panel.
const props = defineProps<{ candidate: Candidate }>();
const open = defineModel<boolean>("open", { required: true });

const match = computed(() => props.candidate.match);
const level = computed(() => matchLevel(match.value.score));
const found = computed(() =>
	match.value.providers.reduce((sum, result) => sum + (result.matched?.length ?? 0), 0)
);
const asked = computed(() =>
	match.value.providers.reduce(
		(sum, result) => sum + (result.matched?.length ?? 0) + (result.missing?.length ?? 0),
		0
	)
);
// Resume skills no provider matched to the job: still worth a look.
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
							Has {{ found }} of {{ plural(asked, "skill") }} the job asks for
						</span>
					</div>
					<Progress :value="match.score" size="md" />
				</section>
				<p v-else-if="candidate.skills.length" class="text-p-base text-ink-gray-6">
					No match score yet: the job's designation has no skills to compare the resume
					with. Add skills to the designation in Setup, Designations.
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
						<h3 class="text-base font-medium text-ink-gray-9">{{ result.label }}</h3>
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
