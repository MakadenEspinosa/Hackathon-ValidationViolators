<script lang="ts">
    import { page } from "$app/state";
    import { getUserScans } from "./utils/DAL";

    const email = $derived(page.url.searchParams.get('email'));
    const dayInfo = $derived(email == null ? [] : getUserScans(email));
</script>

<main>
{#await dayInfo}
    Loading...
{:then days} 
    {console.log(days)}
    {#if days.length == 0}
        No data to display
    {:else}
        {#each days as d}
        <div class="full-day-display">
            <p class="day-display">Day: {d.date}</p>
            {#each d.classes as scans}
                <div class="scan-display">
                    <p class="id-display">ID: {scans.classID}</p>
                    <p class="name-display">Name: {scans.className}</p>
                    <p class="time-display">Time: {scans.scanTime}</p>
                </div>
            {/each}
        </div>
        {/each}
    {/if}
{/await}

</main>

<style>
    .id-display {
        font-weight: normal;
    }

    .full-day-display {
        display: block;
        background-color: var(--border);
        padding: 0.5rem;
        margin: 1rem;
        border-radius: 0.5rem;
    }

    .day-display {
        display: inline-block;
        background-color: var(--border-strong);
        padding: 0.25rem;
        border-radius: 0.25rem;
    }

    .id-display, .name-display, .time-display {
        font-family:Georgia, 'Times New Roman', Times, serif;
    }
</style>