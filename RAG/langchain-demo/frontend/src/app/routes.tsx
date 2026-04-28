import { createBrowserRouter } from "react-router";
import { Login } from "./components/Login";
import { Chat } from "./components/Chat";
import GenerateTests from "./GenerateTests";

export const router = createBrowserRouter([
  {
    path: "/",
    Component: Login,
  },
  {
    path: "/chat",
    Component: Chat,
  },
  {
    path: "/generate-tests",
    Component: GenerateTests,
  },
]);
