# Gold Test Circuits

Hand-built circuits with verified expected relations for validation.

## 1. two_resistor_loop.json
**Circuit:** V-A-V loop (two resistors and voltage source form a triangle)
- Components: A(R), D(R), F(V) all connecting n0-n1
- All three components are parallel to each other

**Expected Relations:**
- A-D: parallel
- A-F: parallel
- D-F: parallel

---

## 2. two_parallel.json
**Circuit:** Two resistors in parallel across the voltage source
- Components: A(R), D(R), F(V) all connecting n0-n1
- Identical to two_resistor_loop structurally

**Expected Relations:**
- A-D: parallel
- A-F: parallel
- D-F: parallel

---

## 3. series_pair.json
**Circuit:** Two resistors in series with voltage source
- Chain: n0-A-n1-D-n2-F-n0
- Node n1 has degree 2 (only A and D connect)
- All nodes have degree 2 (closed loop)

**Expected Relations:**
- A-D: series (share n1, degree 2)
- A-F: series (share n0, degree 2)
- D-F: series (share n2, degree 2)

---

## 4. series_parallel_mix.json
**Circuit:** R in series, then two R in parallel, then R in series
- Chain: n0-A-n1-[D||E]-n2-G-n3-F-n0
- D and E are parallel between n1 and n2

**Expected Relations:**
- A-D: "neither (share n1, but n1 degree = 4, not 2)
- A-E: neither (share n1, degree 4)
- D-E: parallel (same nodes n1-n2)
- D-G: neither (share n2, degree 4)
- E-G: neither (share n2, degree 4)
- A-G: neither (no shared nodes)
- A-F: series (share n0, degree 2)
- G-F: series (share n3, degree 2)

---

## 5. wheatstone_bridge.json
**Circuit:** Classic Wheatstone bridge configuration
- Diamond shape: V at top/bottom, four R on sides, one R across middle
- Bridge resistor H connects the two middle nodes
- Two resistors meeting at the bridge node (n1 or n2) are "neither"

**Expected Relations:**
- A-D: neither (share n0, degree > 2)
- A-E: neither (share n1, degree 3 - bridge node)
- A-H: neither (share n1, degree 3)
- D-G: neither (share n2, degree 3 - bridge node)
- D-H: neither (share n2, degree 3)
- E-G: neither (share n3, degree > 2)
- E-H: neither (share n1, degree 3)
- G-H: neither (share n2, degree 3)
- H-F: neither (no shared nodes)

---

## 6. series_with_source.json
**Circuit:** Single resistor with voltage source
- Components: A(R) and F(V) both connecting n0-n1
- Simplest possible circuit

**Expected Relations:**
- A-F: parallel

---

## 7. three_series.json
**Circuit:** Three resistors in series with voltage source
- Chain: n0-A-n1-D-n2-E-n3-F-n0
- Each internal node has degree 2

**Expected Relations:**
- A-D: series (share n1, degree 2)
- D-E: series (share n2, degree 2)
- A-E: neither (share no nodes)
- A-F: series (share n0, degree 2)
- D-F: neither (no shared nodes)
- E-F: series (share n3, degree 2)

---

## 8. parallel_triple.json
**Circuit:** Three resistors in parallel with voltage source
- Components: A(R), D(R), E(R), F(V) all connecting n0-n1
- All components are parallel to each other

**Expected Relations:**
- A-D: parallel
- A-E: parallel
- D-E: parallel
- A-F: parallel
- D-F: parallel
- E-F: parallel

---

## 9. series_then_parallel.json
**Circuit:** One R in series, then two R in parallel
- Chain: n0-A-n1-[D||E]-n2-F-n0

**Expected Relations:**
- A-D: neither (share n1, degree 4)
- A-E: neither (share n1, degree 4)
- D-E: parallel (same nodes n1-n2)
- A-F: series (share n0, degree 2)
- D-F: neither (share n2, degree > 2)
- E-F: neither (share n2, degree > 2)

---

## 10. parallel_then_series.json
**Circuit:** Two R in parallel, then one R in series
- Chain: n0-[A||D]-n1-E-n2-F-n0

**Expected Relations:**
- A-D: parallel (same nodes n0-n1)
- A-E: neither (share n1, degree 4)
- D-E: neither (share n1, degree 4)
- A-F: neither (share n0, degree > 2)
- D-F: neither (share n0, degree > 2)
- E-F: series (share n2, degree 2)

---

## 11. complex_series_parallel.json
**Circuit:** Series of parallel pairs
- Chain: n0-A-n1-[D||E]-n2-[G||H]-n3-F-n0

**Expected Relations:**
- A-D: neither (share n1, degree 4)
- A-E: neither (share n1, degree 4)
- D-E: parallel (same nodes n1-n2)
- D-G: neither (share n2, degree 4)
- E-G: neither (share n2, degree 4)
- G-H: parallel (same nodes n2-n3)
- A-G: neither (no shared nodes)
- A-H: neither (no shared nodes)

---

## 12. t_network.json
**Circuit:** T-shaped network with 3 branches from central node
- Three resistors meeting at central node n1
- Branch 1: n0-A-n1-D-n2 (with F(V) from n2 to n0)
- Branch 2: n1-E-n3 (with G(C) from n3 to n0)
- Central node n1 has degree 4

**Expected Relations:**
- A-D: neither (share n1, degree 4)
- A-E: neither (share n1, degree 4)
- D-E: neither (no shared nodes)
- A-F: neither (share n0, degree > 2)
- D-F: series (share n2, degree 2)
- E-G: series (share n3, degree 2)
- A-G: neither (share n0, degree > 2)
