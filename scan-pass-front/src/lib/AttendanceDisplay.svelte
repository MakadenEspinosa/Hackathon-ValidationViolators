<script lang="ts">
    import { page } from "$app/state";
    import { getUserScans } from "./utils/DAL";

    const email = $derived(page.url.searchParams.get('email'));
    const dayInfo = $derived(email ? getUserScans(email) : []);

    // Class name/id
    // Time scanned in
    // Presence recorded

</script>

<main>
{#await dayInfo}
    Loading...
{:then days} 
    {#if !days}
        No data to display
    {:else}
        {#each days as d}
            <p>Day: {d.date}</p>
            {#each d.classes as scans}
                <div class="scan-display">
                    <p>ID: {scans.classID}</p>
                    <p>Name: {scans.className}</p>
                    <p>Time: {scans.scanTime}</p>
                </div>
            {/each}
        {/each}
    {/if}
{/await}

</main>

<style>

</style>