#!/bin/sh
# Submissions run as `judge`, which must not read the test cases.
chmod 700 /problems
iptables -F
iptables -A OUTPUT -m owner --uid-owner 0 -j ACCEPT
iptables -A OUTPUT -j DROP
