# Cleanup manifest

Status: five obsolete generated Site upload packages deleted and absence verified, 2026-11-07.
Method: explicit filenames; resolve parent directory; verify tracked in the Site
repository; retain newest package. Recovery: restore exact file from the Site
repository's pre-cleanup HEAD `435d87443706c862ed3253385213cd1e6236d2b7`.
No research results or application source are removed. No site publication is performed.

| Path under csc-demo | SHA256 |
|---|---|
| csc-guided-tour-v5.tar.gz | 1B3A497EAA9313F37F85D509761CAAB43832B6B844C5424C6B71DBB5A32D06BB |
| csc-shadow-observatory-v2.tar.gz | 88BBEDA77DBCA641C9FF0D937A1F57C3F4CD1904B15F5AF82C285B38577874C5 |
| csc-shadow-observatory.tar.gz | 031DB94045CCAF1AD78FE68632BFDC6DE9E25C7E0988B7398A4BA717F0ABAD49 |
| csc-traffic-canvas-v4.tar.gz | E4488568E92D9726AA21B615714182E1E6D66B63C47BBF24E7A52BF62A28F415 |
| csc-traffic-lab-v3.tar.gz | 41CF2D81DFA84CD3AC14853BF0DCCE860301D6E79A350E6558DEB78E9D995994 |

Other old files have not been established unused. In particular the Gate B image
tar may be required to restore node preload. Preserve it and historical evidence.
