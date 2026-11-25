import { mount } from "svelte";

import "./styles/index.css";
import App from "./App.svelte";
import { enableGameFont } from "./lib/fonts";

const target = document.getElementById("app");
if (target === null) throw new Error("The page has no #app element.");

void enableGameFont();

export default mount(App, { target });
