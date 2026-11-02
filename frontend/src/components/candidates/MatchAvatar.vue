<script setup lang="ts">
import { computed } from "vue";
import UserAvatar from "../UserAvatar.vue";
import { matchTier } from "../../data/candidates";

// A candidate's avatar inside their match score, as on the Candidates boards: an open
// ring (the gap at the bottom) that fills with the score, and the score in a pill under
// it. Green from 80%, amber from 65%, else gray. Without a score, the avatar alone, in
// the same box so rows stay aligned.
const props = defineProps<{ label: string; score: number | null }>();

// The ring: radius 15 in a 36 box. The track is 80% of the circle, turned so its gap
// is at the bottom; the score fills that track.
const CIRCLE = 2 * Math.PI * 15;
const TRACK = CIRCLE * 0.8;
const COLORS = {
	green: { arc: "var(--surface-green-6)", pill: "bg-surface-green-2 text-ink-green-7" },
	amber: { arc: "var(--surface-amber-6)", pill: "bg-surface-amber-2 text-ink-amber-8" },
	gray: { arc: "var(--surface-gray-6)", pill: "bg-surface-gray-2 text-ink-gray-6" },
};

const ring = computed(() => {
	if (props.score == null) return null;
	const score = Math.min(Math.max(props.score, 0), 100);
	return {
		percent: Math.round(score),
		dash: `${((score / 100) * TRACK).toFixed(1)} ${CIRCLE.toFixed(1)}`,
		...COLORS[matchTier(score)],
	};
});
</script>

<template>
	<span
		class="relative block h-10 w-9 shrink-0"
		:role="ring ? 'img' : undefined"
		:aria-label="ring ? `${ring.percent}% match` : undefined"
	>
		<svg
			v-if="ring"
			viewBox="0 0 36 36"
			class="absolute left-0 top-0 size-9 rotate-[126deg]"
			aria-hidden="true"
		>
			<circle
				cx="18"
				cy="18"
				r="15"
				fill="none"
				stroke="var(--surface-gray-3)"
				stroke-width="1.5"
				stroke-linecap="round"
				:stroke-dasharray="`${TRACK.toFixed(1)} ${CIRCLE.toFixed(1)}`"
			/>
			<circle
				v-if="ring.percent > 0"
				cx="18"
				cy="18"
				r="15"
				fill="none"
				:stroke="ring.arc"
				stroke-width="1.5"
				stroke-linecap="round"
				:stroke-dasharray="ring.dash"
			/>
		</svg>
		<UserAvatar :label="label" size="md" class="absolute left-1.5 top-1.5" />
		<span
			v-if="ring"
			class="absolute bottom-0 left-1/2 flex h-3.5 -translate-x-1/2 items-center whitespace-nowrap rounded-full px-1 text-2xs font-semibold tabular-nums ring-[1.5px] ring-[var(--nh-card-bg,var(--surface-base))]"
			:class="ring.pill"
			aria-hidden="true"
			>{{ ring.percent }}%</span
		>
	</span>
</template>
