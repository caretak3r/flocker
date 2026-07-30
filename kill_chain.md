# Flock Kill Chain

```mermaid
graph TD
    %% Define Styles
    classDef phase fill:#f9f,stroke:#333,stroke-width:2px;
    classDef anon fill:#bbf,stroke:#333,stroke-width:2px,stroke-dasharray: 5 5;
    classDef target fill:#ff9,stroke:#333,stroke-width:2px;
    classDef c2 fill:#bfb,stroke:#333,stroke-width:2px;

    subgraph Anonymity_Layers [Anonymity & Obfuscation Layers]
        direction TB
        AL1["<b>Network Layer</b><br/>(Proxy Rotation + Jitter)"]:::anon
        AL2["<b>Payload Layer</b><br/>(Polymorphic Wrapping)"]:::anon
        AL3["<b>Exfil Layer</b><br/>(Protocol Mimicry)"]:::anon
    end

    %% The Kill Chain Flow
    Start((Start)) --> Recon[<b>1. Reconnaissance Phase</b>]:::phase
    
    %% Recon Path
    Recon -.-> AL1
    AL1 -.-> Target{Target Asset}:::target
    Target -- "Discovery Data" --> Weapon[<b>2. Weaponization Phase</b>]:::phase

    %% Weaponization Path
    Weapon -.-> AL2
    AL2 -.-> Payload[Obfuscated Payload]:::phase
    Payload -- "Exploitation" --> Target

    %% Exfiltration Path
    Target -- "Exfiltrated Data" --> Exfil[<b>3. Exfiltration Phase</b>]:::phase
    Exfil -.-> AL3
    AL3 -.-> C2[(<b>C2 Server</b><br/>Command & Control)]:::c2

    %% Connections between phases
    Weapon --> Exfil

    %% Legend/Notes
    subgraph Legend
        L1[Standard Operation]:::phase
        L2[Anonymity Mechanism]:::anon
    end
```
