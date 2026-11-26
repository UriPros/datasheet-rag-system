"""Position the user's messages on the right of the chat."""

CHAT_CSS = """
<style>
[class*="st-key-user-message-"] [data-testid="stChatMessage"] {
    flex-direction: row-reverse;
    margin-left: auto;
    width: fit-content;
    max-width: 85%;
}
</style>
"""
