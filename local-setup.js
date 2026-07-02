
/**
 * LOCAL LEARNING SETUP
 * 
 * In professional web development, we don't paste API keys directly into code 
 * that goes into a repository. We use "Environment Variables" (process.env).
 * 
 * However, to run this project locally without a complex build tool, 
 * we use this script to simulate that environment.
 * 
 * INSTRUCTIONS:
 * 1. Go to https://aistudio.google.com/app/apikey to get a free Gemini API Key.
 * 2. Paste it inside the quotes below.
 */

window.process = {
  env: {
    // PASTE YOUR KEY HERE (Keep the quotes!)
    API_KEY: "YOUR_API_KEY_HERE"
  }
};

console.log("Local environment loaded. API Key configured.");
