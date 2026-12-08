// SPDX-License-Identifier: Apache-2.0
/// Screen chrome — the AppBar/Scaffold equivalent shared by all screens.
import type { ReactNode } from 'react';

export function Screen({
  title,
  actions,
  children,
}: {
  title: string;
  actions?: ReactNode;
  children: ReactNode;
}): ReactNode {
  return (
    <div className="screen">
      <header className="app-bar">
        <h1 className="app-bar-title">{title}</h1>
        {actions !== undefined ? <div className="app-bar-actions">{actions}</div> : null}
      </header>
      <main className="screen-body">{children}</main>
    </div>
  );
}
