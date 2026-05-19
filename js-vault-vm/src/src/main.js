import "./styles.css";
import { decodeStage1 } from "./vm1/runtime.js";
import { executeVm2 } from "./vm2/runtime.js";

const form = document.getElementById("unlockForm");
const passwordInput = document.getElementById("password");
const messageNode = document.getElementById("message");
const flagNode = document.getElementById("flagOutput");
const runtimeState = document.getElementById("runtimeState");
const stageUrl = document.querySelector('meta[name="vault-stage"]').content;

let stagePromise;

async function loadVmPackage() {
  if (!stagePromise) {
    stagePromise = fetch(stageUrl)
      .then((response) => {
        if (!response.ok) {
          throw new Error("stage fetch failed");
        }
        return response.arrayBuffer();
      })
      .then((buffer) => decodeStage1(buffer));
  }

  return stagePromise;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  messageNode.textContent = "Bootstrapping recovery runtime...";
  flagNode.textContent = "No archive content decoded.";
  flagNode.classList.add("dimmed");
  runtimeState.textContent = "Running";

  try {
    const vmPackage = await loadVmPackage();
    const result = executeVm2(vmPackage, passwordInput.value);

    messageNode.textContent = result.message;
    if (result.ok) {
      runtimeState.textContent = "Unlocked";
      flagNode.textContent = result.flag;
      flagNode.classList.remove("dimmed");
    } else {
      runtimeState.textContent = "Locked";
    }
  } catch (_error) {
    runtimeState.textContent = "Fault";
    messageNode.textContent = "Runtime initialization failed.";
  }
});
