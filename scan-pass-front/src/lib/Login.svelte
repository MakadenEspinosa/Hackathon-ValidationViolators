<script lang="ts">
    import { goto } from "$app/navigation";

    let email: string = $state(''); // The actual email once the form has been submitted
    let text: string = $state(''); // The current text in the email box

    let errorText: string | undefined = $state(undefined) // Error text that can specific to what went wrong

    const DashBaseURL = "/dashboard";

    function login(e: SubmitEvent) {
        e.preventDefault();
        email = text;

        if (!isValidEmail(email)) {
            return;
        }

        goto(`${DashBaseURL}?email=${email}`);
    }

    function isValidEmail(input: string): Boolean {
        if (!input.endsWith("@student.neumont.edu")) {
            setError("Email must be a valid neumont student email");
            return false;
        }

        // TODO - more complete check as to if the email is valid (Check DB?)
        
        return true;
    }

    function setError(e: string | undefined) {
        errorText = e;
    }
</script>

<main>
    <p>Enter your email to see your attendance: </p>
    {#if errorText != undefined}
        <p class="error-message">{errorText}</p>
    {/if}
    <form onsubmit={login}>
        <input type="text" bind:value={text} placeholder="Your Student Email" />
    </form>
</main>

<style>
    .error-message {
        color: var(--danger);
    }
</style>