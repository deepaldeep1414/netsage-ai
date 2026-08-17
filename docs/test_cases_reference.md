# NetSage AI — Test Cases Reference Guide

This document contains all 30 benchmark troubleshooting cases. Use this reference to manually create and test cases through the NetSage AI **New Case** web interface.

---

## 1. VLAN Issues (`vlan`)

### Case 1: VLAN10 access port never joined VLAN
- **Title:** `VLAN10 access port never joined VLAN`
- **Issue Type:** `vlan`
- **Severity:** `medium`
- **Concept Tag:** `vlan-assignment`
- **Expected Fault:** `Missing/incorrect VLAN assignment on access port`
- **Expected OSI Layer:** `Layer 2`
- **Symptom:**
  ```text
  PC0 on Switch1 Fa0/2 cannot reach any host in VLAN 10, including the default gateway, despite correct IP config.
  ```
- **Topology Notes:**
  ```text
  Switch1 Fa0/2 should be an access port in VLAN 10. Router1 subinterface Gi0/0.10 handles VLAN 10 routing.
  ```
- **Show Outputs:**
  ```text
  Switch1# show vlan brief
  VLAN Name    Status  Ports
  1    default  active  Fa0/3, Fa0/4
  10   VLAN10   active  Fa0/5
  (Fa0/2 not listed under VLAN 10 -- still in VLAN 1)
  ```

---

### Case 2: Trunk missing allowed VLAN
- **Title:** `Trunk missing allowed VLAN`
- **Issue Type:** `vlan`
- **Severity:** `high`
- **Concept Tag:** `trunk-config`
- **Expected Fault:** `VLAN not permitted on trunk allowed list`
- **Expected OSI Layer:** `Layer 2`
- **Symptom:**
  ```text
  Hosts in VLAN 20 on Switch2 cannot reach VLAN 20 hosts on Switch1 across the trunk link.
  ```
- **Topology Notes:**
  ```text
  Switch1 Gi0/1 and Switch2 Gi0/1 form an 802.1Q trunk carrying VLANs 10,20,30.
  ```
- **Show Outputs:**
  ```text
  Switch1# show interfaces trunk
  Port    Vlans allowed on trunk
  Gi0/1   10,30
  (VLAN 20 missing from allowed list)
  ```

---

### Case 3: Native VLAN mismatch across trunk
- **Title:** `Native VLAN mismatch across trunk`
- **Issue Type:** `vlan`
- **Severity:** `medium`
- **Concept Tag:** `native-vlan-mismatch`
- **Expected Fault:** `Native VLAN mismatch between trunk peers`
- **Expected OSI Layer:** `Layer 2`
- **Symptom:**
  ```text
  Intermittent connectivity and CDP native VLAN mismatch warnings between Switch1 and Switch3.
  ```
- **Topology Notes:**
  ```text
  Trunk link Switch1 Gi0/2 <-> Switch3 Gi0/1 intended to use native VLAN 99 on both ends.
  ```
- **Show Outputs:**
  ```text
  Switch1# show interfaces gi0/2 switchport
  Administrative Native VLAN tagging: 99
  Switch3# show interfaces gi0/1 switchport
  Administrative Native VLAN tagging: 1
  %CDP-4-NATIVE_VLAN_MISMATCH: Native VLAN mismatch discovered on GigabitEthernet0/1
  ```

---

### Case 4: Wrong access VLAN on printer port
- **Title:** `Wrong access VLAN on printer port`
- **Issue Type:** `vlan`
- **Severity:** `low`
- **Concept Tag:** `wrong-access-vlan`
- **Expected Fault:** `Port assigned to wrong access VLAN`
- **Expected OSI Layer:** `Layer 2`
- **Symptom:**
  ```text
  Network printer on Switch2 Fa0/8 is unreachable from the VLAN 10 print server subnet.
  ```
- **Topology Notes:**
  ```text
  Fa0/8 should be access VLAN 10 (printers); currently appears misconfigured.
  ```
- **Show Outputs:**
  ```text
  Switch2# show running-config interface fa0/8
  interface FastEthernet0/8
   switchport mode access
   switchport access vlan 30
  ```

---

## 2. Default Gateway Issues (`gateway`)

### Case 5: Default gateway outside host subnet
- **Title:** `Default gateway outside host subnet`
- **Issue Type:** `gateway`
- **Severity:** `high`
- **Concept Tag:** `gateway-subnet-mismatch`
- **Expected Fault:** `Configured gateway is outside the host's subnet`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  PC2 (192.168.30.15/24) cannot reach any remote network; local VLAN traffic works fine.
  ```
- **Topology Notes:**
  ```text
  PC2 is in VLAN 30, subnet 192.168.30.0/24. Router1 Gi0/0.30 should be 192.168.30.1.
  ```
- **Show Outputs:**
  ```text
  PC2 > ipconfig
  IPv4 Address: 192.168.30.15
  Subnet Mask: 255.255.255.0
  Default Gateway: 192.168.31.1
  ```

---

### Case 6: Gateway configured but unreachable
- **Title:** `Gateway configured but unreachable`
- **Issue Type:** `gateway`
- **Severity:** `high`
- **Concept Tag:** `gateway-unreachable`
- **Expected Fault:** `Gateway interface down, gateway unreachable from host`
- **Expected OSI Layer:** `Layer 1`
- **Symptom:**
  ```text
  PC3 can ping its gateway's interface from another VLAN via traceroute hop but direct ping from PC3 itself times out.
  ```
- **Topology Notes:**
  ```text
  PC3 gateway 192.168.40.1 on Router1 Gi0/0.40, interface should be up/up.
  ```
- **Show Outputs:**
  ```text
  Router1# show ip interface brief
  GigabitEthernet0/0.40  192.168.40.1  YES manual  down  down
  ```

---

### Case 7: Static IP host missing gateway entirely
- **Title:** `Static IP host missing gateway entirely`
- **Issue Type:** `gateway`
- **Severity:** `medium`
- **Concept Tag:** `missing-gateway`
- **Expected Fault:** `No default gateway configured on host`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  PC4 can reach other hosts in the same VLAN but nothing outside it; no error shown in local connectivity.
  ```
- **Topology Notes:**
  ```text
  PC4 statically configured; VLAN 50 gateway is Router2 Gi0/1.50 at 192.168.50.1.
  ```
- **Show Outputs:**
  ```text
  PC4 > ipconfig
  IPv4 Address: 192.168.50.22
  Subnet Mask: 255.255.255.0
  Default Gateway: (none configured)
  ```

---

## 3. DHCP Issues (`dhcp`)

### Case 8: PC receives no DHCP lease at all
- **Title:** `PC receives no DHCP lease at all`
- **Issue Type:** `dhcp`
- **Severity:** `high`
- **Concept Tag:** `no-dhcp-lease`
- **Expected Fault:** `DHCP pool not configured / service not running`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  PC5 shows an APIPA address 169.254.x.x and cannot communicate with anything, including its own gateway.
  ```
- **Topology Notes:**
  ```text
  PC5 connects to Switch1 Fa0/6, VLAN 10. Router1 runs the DHCP service for pool VLAN10_POOL.
  ```
- **Show Outputs:**
  ```text
  Router1# show ip dhcp pool VLAN10_POOL
  %Error: DHCP pool VLAN10_POOL not found
  (pool never created / service not started)
  ```

---

### Case 9: DHCP pool subnet mismatch
- **Title:** `DHCP pool subnet mismatch`
- **Issue Type:** `dhcp`
- **Severity:** `medium`
- **Concept Tag:** `dhcp-wrong-pool`
- **Expected Fault:** `DHCP pool network does not match VLAN subnet`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  PC6 gets an APIPA address; VLAN 10 clients intermittently fail to lease addresses.
  ```
- **Topology Notes:**
  ```text
  VLAN 10 subnet is 192.168.10.0/24; DHCP pool VLAN10_POOL should match.
  ```
- **Show Outputs:**
  ```text
  Router1# show ip dhcp pool VLAN10_POOL
  Pool VLAN10_POOL: network 192.168.20.0 255.255.255.0
  ```

---

### Case 10: Client IP falls in DHCP excluded range
- **Title:** `Client IP falls in DHCP excluded range`
- **Issue Type:** `dhcp`
- **Severity:** `medium`
- **Concept Tag:** `dhcp-excluded-range`
- **Expected Fault:** `Excluded address range too large, starves the DHCP pool`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  New devices intermittently fail to get an address while existing devices keep working; pool appears to run out early.
  ```
- **Topology Notes:**
  ```text
  Pool VLAN20_POOL for 192.168.20.0/24; excluded-address range should only cover .1-.10 for infrastructure.
  ```
- **Show Outputs:**
  ```text
  Router1# show running-config | include excluded
  ip dhcp excluded-address 192.168.20.1 192.168.20.200
  ```

---

### Case 11: DHCP option 3 (gateway) missing from pool
- **Title:** `DHCP option 3 (gateway) missing from pool`
- **Issue Type:** `dhcp`
- **Severity:** `medium`
- **Concept Tag:** `dhcp-missing-option`
- **Expected Fault:** `DHCP pool missing default-router (gateway) option`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Clients receive a valid IP and mask from DHCP but cannot reach anything outside their own subnet.
  ```
- **Topology Notes:**
  ```text
  Pool VLAN30_POOL for 192.168.30.0/24; default-router option expected to be 192.168.30.1.
  ```
- **Show Outputs:**
  ```text
  Router1# show ip dhcp pool VLAN30_POOL
  Pool VLAN30_POOL:
   network 192.168.30.0 255.255.255.0
   dns-server 8.8.8.8
  (no default-router line present)
  ```

---

## 4. DNS Issues (`dns`)

### Case 12: Hostname resolution fails, IP works
- **Title:** `Hostname resolution fails, IP works`
- **Issue Type:** `dns`
- **Severity:** `medium`
- **Concept Tag:** `wrong-dns-server`
- **Expected Fault:** `Client points at wrong/unreachable DNS server address`
- **Expected OSI Layer:** `Layer 7`
- **Symptom:**
  ```text
  PC7 can ping 192.168.60.10 directly but 'ping fileserver.netsage.local' fails to resolve.
  ```
- **Topology Notes:**
  ```text
  DNS server 192.168.60.5 should be reachable; PC7 configured via DHCP option 6.
  ```
- **Show Outputs:**
  ```text
  PC7 > ping fileserver.netsage.local
  Ping request could not find host fileserver.netsage.local.
  PC7 > ipconfig /all
  DNS Servers: 192.168.61.5
  ```

---

### Case 13: DNS server unreachable due to ACL
- **Title:** `DNS server unreachable due to ACL`
- **Issue Type:** `dns`
- **Severity:** `high`
- **Concept Tag:** `dns-blocked-by-acl`
- **Expected Fault:** `ACL blocking DNS (UDP/53) traffic to the DNS server`
- **Expected OSI Layer:** `Layer 4`
- **Symptom:**
  ```text
  All hostname lookups from VLAN 70 fail; direct IP connectivity to the DNS server subnet also fails.
  ```
- **Topology Notes:**
  ```text
  DNS server 192.168.70.5 in server VLAN; ACL 110 applied on Router1 Gi0/2 may be over-broad.
  ```
- **Show Outputs:**
  ```text
  Router1# show access-lists 110
  10 deny udp any any eq 53
  20 permit ip any any
  ```

---

### Case 14: Missing A record for internal host
- **Title:** `Missing A record for internal host`
- **Issue Type:** `dns`
- **Severity:** `low`
- **Concept Tag:** `missing-dns-record`
- **Expected Fault:** `Missing/incorrect DNS record for internal host`
- **Expected OSI Layer:** `Layer 7`
- **Symptom:**
  ```text
  Users can resolve external domains fine but internal host 'server1.netsage.local' fails to resolve for everyone.
  ```
- **Topology Notes:**
  ```text
  Internal DNS server 192.168.80.5 hosts the netsage.local zone.
  ```
- **Show Outputs:**
  ```text
  Server1(dns)# show running-config | include server1
  (no matching A record entry found in zone file)
  ```

---

## 5. Routing Issues (`routing`)

### Case 15: Missing static route to remote LAN
- **Title:** `Missing static route to remote LAN`
- **Issue Type:** `routing`
- **Severity:** `high`
- **Concept Tag:** `missing-static-route`
- **Expected Fault:** `No route to destination network in routing table`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  VLAN 10 hosts cannot reach VLAN 90 hosts on a different router; both routers are otherwise up.
  ```
- **Topology Notes:**
  ```text
  Router1 (VLAN 10) and Router3 (VLAN 90) connect via a serial link 10.0.0.0/30; static routing is used, no dynamic protocol.
  ```
- **Show Outputs:**
  ```text
  Router1# show ip route
  Gateway of last resort is not set
  10.0.0.0/30 is directly connected, Serial0/0/0
  C 192.168.10.0/24 is directly connected, Gi0/0
  (no route to 192.168.90.0/24)
  ```

---

### Case 16: Wrong next-hop on static route
- **Title:** `Wrong next-hop on static route`
- **Issue Type:** `routing`
- **Severity:** `medium`
- **Concept Tag:** `wrong-next-hop`
- **Expected Fault:** `Static route configured with incorrect next-hop address`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Traffic toward VLAN 100 times out one hop before its destination; traceroute stalls at Router2.
  ```
- **Topology Notes:**
  ```text
  Static route on Router2 should point to Router4's serial interface 10.0.0.6 for 192.168.100.0/24.
  ```
- **Show Outputs:**
  ```text
  Router2# show running-config | include ip route
  ip route 192.168.100.0 255.255.255.0 10.0.0.2
  ```

---

### Case 17: No default route for internet-bound traffic
- **Title:** `No default route for internet-bound traffic`
- **Issue Type:** `routing`
- **Severity:** `high`
- **Concept Tag:** `missing-default-route`
- **Expected Fault:** `No default route configured for internet-bound traffic`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Internal VLANs can reach each other but nothing can reach the simulated ISP/edge network.
  ```
- **Topology Notes:**
  ```text
  Edge Router5 connects to the simulated ISP via Gi0/3; internal routers rely on a default route pointing to Router5.
  ```
- **Show Outputs:**
  ```text
  Router1# show ip route
  Gateway of last resort is not set
  (no ip route 0.0.0.0 0.0.0.0 entry present)
  ```

---

### Case 18: Inter-VLAN routing not enabled on router-on-a-stick
- **Title:** `Inter-VLAN routing not enabled on router-on-a-stick`
- **Issue Type:** `routing`
- **Severity:** `medium`
- **Concept Tag:** `inter-vlan-routing`
- **Expected Fault:** `Router subinterface for inter-VLAN routing is down`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  VLAN 10 and VLAN 20 hosts can reach their own gateway but not each other, despite both subinterfaces existing.
  ```
- **Topology Notes:**
  ```text
  Router1 Gi0/0 should be a router-on-a-stick trunk with subinterfaces Gi0/0.10 and Gi0/0.20.
  ```
- **Show Outputs:**
  ```text
  Router1# show ip interface brief
  GigabitEthernet0/0        unassigned  YES unset  up  up
  GigabitEthernet0/0.10      192.168.10.1  YES manual  up  up
  GigabitEthernet0/0.20      192.168.20.1  YES manual  administratively down  down
  ```

---

### Case 19: Routing loop from misconfigured static routes
- **Title:** `Routing loop from misconfigured static routes`
- **Issue Type:** `routing`
- **Severity:** `high`
- **Concept Tag:** `routing-loop`
- **Expected Fault:** `Static routes on two routers form a routing loop`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Traceroute to 192.168.110.0/24 bounces between Router2 and Router3 and never completes; high latency reported.
  ```
- **Topology Notes:**
  ```text
  Router2 and Router3 both have static routes for 192.168.110.0/24 that point at each other instead of the correct next hop.
  ```
- **Show Outputs:**
  ```text
  Router2# show ip route 192.168.110.0
  Routing entry for 192.168.110.0/24
   Known via 'static', 1 next hop
   10.0.1.2 via Serial0/1/0 (points back to Router3, which points back to Router2)
  ```

---

## 6. Access Control List (ACL) Issues (`acl`)

### Case 20: ACL blocks ICMP but rubric traffic is TCP
- **Title:** `ACL blocks ICMP but rubric traffic is TCP`
- **Issue Type:** `acl`
- **Severity:** `low`
- **Concept Tag:** `acl-blocks-icmp`
- **Expected Fault:** `ACL denies ICMP specifically; other protocols unaffected`
- **Expected OSI Layer:** `Layer 4`
- **Symptom:**
  ```text
  Ping between PC8 (VLAN 20) and Server2 (VLAN 30) fails, but the file-share application actually works fine.
  ```
- **Topology Notes:**
  ```text
  ACL 120 applied inbound on Router1 Gi0/1 (VLAN 30 subinterface).
  ```
- **Show Outputs:**
  ```text
  Router1# show access-lists 120
  10 deny icmp any any
  20 permit ip any any
  ```

---

### Case 21: ACL blocks a specific TCP port
- **Title:** `ACL blocks a specific TCP port`
- **Issue Type:** `acl`
- **Severity:** `high`
- **Concept Tag:** `acl-blocks-port`
- **Expected Fault:** `ACL explicitly denies the required TCP port (80)`
- **Expected OSI Layer:** `Layer 4`
- **Symptom:**
  ```text
  Users on VLAN 40 cannot reach the web server on VLAN 50 (port 80), though ping between them succeeds.
  ```
- **Topology Notes:**
  ```text
  ACL 130 applied inbound on Router2 Gi0/2 (VLAN 50 subinterface), intended to allow HTTP.
  ```
- **Show Outputs:**
  ```text
  Router2# show access-lists 130
  10 deny tcp any any eq 80
  20 permit ip any any
  ```

---

### Case 22: ACL applied in wrong direction
- **Title:** `ACL applied in wrong direction`
- **Issue Type:** `acl`
- **Severity:** `medium`
- **Concept Tag:** `acl-wrong-direction`
- **Expected Fault:** `ACL applied to the wrong traffic direction on the interface`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Server3 (VLAN 60) can initiate connections outbound fine, but no inbound client traffic ever reaches it.
  ```
- **Topology Notes:**
  ```text
  ACL 140 intended to filter inbound client traffic to Server3's VLAN 60 subinterface on Router3 Gi0/0.60.
  ```
- **Show Outputs:**
  ```text
  Router3# show ip interface gi0/0.60
   Outgoing access list is 140
   Inbound access list is not set
  (ACL 140 applied 'out' instead of 'in')
  ```

---

### Case 23: Guest VLAN not isolated from internal ACL gap
- **Title:** `Guest VLAN not isolated from internal ACL gap`
- **Issue Type:** `acl`
- **Severity:** `high`
- **Concept Tag:** `acl-missing-isolation-rule`
- **Expected Fault:** `ACL missing the deny rule needed for guest network isolation`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Guest wireless clients on VLAN 200 can reach internal file server VLAN 30, which violates the intended isolation design.
  ```
- **Topology Notes:**
  ```text
  ACL 150 should deny VLAN 200 -> VLAN 30 access but permit VLAN 200 -> internet; applied on Router4 Gi0/1.200.
  ```
- **Show Outputs:**
  ```text
  Router4# show access-lists 150
  10 permit ip any any
  (no explicit deny for 192.168.30.0/24 present -- guest isolation rule missing)
  ```

---

## 7. NAT Issues (`nat`)

### Case 24: Missing NAT translation for outbound traffic
- **Title:** `Missing NAT translation for outbound traffic`
- **Issue Type:** `nat`
- **Severity:** `high`
- **Concept Tag:** `nat-not-configured`
- **Expected Fault:** `NAT overload not configured on the edge router`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Internal VLAN 10 hosts can reach each other and internal servers but cannot reach the simulated internet/outside network.
  ```
- **Topology Notes:**
  ```text
  Router5 (edge) should NAT overload internal traffic on Gi0/0 (inside) to the outside interface Gi0/3.
  ```
- **Show Outputs:**
  ```text
  Router5# show ip nat translations
  (no translations present)
  Router5# show running-config | include ip nat
  (no 'ip nat inside source list ... interface Gi0/3 overload' line found)
  ```

---

### Case 25: Inside/outside interfaces reversed
- **Title:** `Inside/outside interfaces reversed`
- **Issue Type:** `nat`
- **Severity:** `medium`
- **Concept Tag:** `nat-inside-outside-swapped`
- **Expected Fault:** `'ip nat inside'/'ip nat outside' applied to the wrong interfaces`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  NAT is configured but outbound connections from internal hosts still fail; translations table stays empty.
  ```
- **Topology Notes:**
  ```text
  Router5 Gi0/0 (internal LAN) and Gi0/3 (ISP-facing) -- inside/outside roles may be swapped in config.
  ```
- **Show Outputs:**
  ```text
  Router5# show running-config | include ip nat
  interface GigabitEthernet0/0
   ip nat outside
  interface GigabitEthernet0/3
   ip nat inside
  ```

---

### Case 26: NAT ACL reference does not match internal subnet
- **Title:** `NAT ACL reference does not match internal subnet`
- **Issue Type:** `nat`
- **Severity:** `medium`
- **Concept Tag:** `nat-acl-incomplete`
- **Expected Fault:** `NAT-referenced ACL does not include all internal subnets`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Only some internal hosts can reach the outside network; hosts in VLAN 90 specifically never get a NAT translation.
  ```
- **Topology Notes:**
  ```text
  NAT ACL 1 should permit all internal subnets including 192.168.90.0/24 for the overload pool.
  ```
- **Show Outputs:**
  ```text
  Router5# show access-lists 1
  10 permit 192.168.10.0 0.0.0.255
  20 permit 192.168.20.0 0.0.0.255
  (192.168.90.0/24 not included)
  ```

---

## 8. Wireless Issues (`wireless`)

### Case 27: Wireless clients mapped to wrong VLAN
- **Title:** `Wireless clients mapped to wrong VLAN`
- **Issue Type:** `wireless`
- **Severity:** `medium`
- **Concept Tag:** `wireless-vlan-mapping`
- **Expected Fault:** `Staff SSID incorrectly mapped to the guest VLAN`
- **Expected OSI Layer:** `Layer 2`
- **Symptom:**
  ```text
  Laptops on the 'Staff' SSID get an IP address but end up in the guest subnet and can't reach internal file shares.
  ```
- **Topology Notes:**
  ```text
  WLAN controller/AP should map SSID 'Staff' to VLAN 10; SSID 'Guest' to VLAN 200.
  ```
- **Show Outputs:**
  ```text
  AP1# show running-config | include vlan
  ssid Staff
   vlan 200
  ssid Guest
   vlan 200
  ```

---

### Case 28: Guest wireless not isolated from internal network
- **Title:** `Guest wireless not isolated from internal network`
- **Issue Type:** `wireless`
- **Severity:** `high`
- **Concept Tag:** `wireless-guest-isolation`
- **Expected Fault:** `Guest wireless VLAN lacks proper isolation from internal network`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Devices on the Guest SSID can browse to internal servers, which should be blocked per the security design.
  ```
- **Topology Notes:**
  ```text
  Guest SSID maps to VLAN 200; VLAN 200 should be isolated by ACL 150 (see also the related ACL case).
  ```
- **Show Outputs:**
  ```text
  AP2# show wlan summary
  WLAN Profile Name  SSID  VLAN  Security
  Guest-WLAN         Guest 200   WPA2
  (VLAN 200 present but ACL isolation not confirmed applied)
  ```

---

### Case 29: Wireless client fails to get valid addressing
- **Title:** `Wireless client fails to get valid addressing`
- **Issue Type:** `wireless`
- **Severity:** `medium`
- **Concept Tag:** `wireless-no-dhcp`
- **Expected Fault:** `Wireless clients on Staff SSID not receiving DHCP offers`
- **Expected OSI Layer:** `Layer 3`
- **Symptom:**
  ```text
  Devices connect to the 'Staff' SSID (correct password, associates fine) but never receive a usable IP address.
  ```
- **Topology Notes:**
  ```text
  Staff SSID VLAN 10 relies on the same DHCP pool VLAN10_POOL used by wired VLAN 10 clients.
  ```
- **Show Outputs:**
  ```text
  PC-Wireless1 > ipconfig
  IPv4 Address: 169.254.12.4
  Subnet Mask: 255.255.0.0
  (AP1 associated, but no DHCP offer received)
  ```

---

### Case 30: SSID broadcasting on the wrong AP/wrong coverage area
- **Title:** `SSID broadcasting on the wrong AP/wrong coverage area`
- **Issue Type:** `wireless`
- **Severity:** `low`
- **Concept Tag:** `wireless-ssid-scope`
- **Expected Fault:** `AP broadcasting an SSID outside its intended coverage/security zone`
- **Expected OSI Layer:** `Layer 2`
- **Symptom:**
  ```text
  Students report the 'Staff' SSID is visible and joinable from the guest lobby area, which should only see 'Guest'.
  ```
- **Topology Notes:**
  ```text
  AP3 in the lobby should only broadcast SSID 'Guest'; AP1/AP2 in staff areas broadcast 'Staff'.
  ```
- **Show Outputs:**
  ```text
  AP3# show running-config | include ssid
  ssid Staff
  ssid Guest
  (AP3 configured with both SSIDs; should only have Guest)
  ```
