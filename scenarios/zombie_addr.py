#!/usr/bin/env python3
import time
from time import sleep
from commander import Commander


class ZombieAddr(Commander):
    def set_test_params(self):
        self.num_nodes = 0

    def add_options(self, parser):
        parser.description = "Zombie addr simulation"
        parser.usage = "warnet run /path/to/zombie_addr.py"

    def run_test(self):
        self.log.info(f"Network has {len(self.nodes)} nodes")

        addnode_lists = {
            "tank-0000": ["tank-0001","tank-0014","tank-0010","tank-0002","tank-0008","tank-0015","tank-0016","tank-0005"],
            "tank-0001": ["tank-0002","tank-0017","tank-0008","tank-0010","tank-0007","tank-0006","tank-0012","tank-0016"],
            "tank-0002": ["tank-0003","tank-0007","tank-0010","tank-0017","tank-0013","tank-0006","tank-0018"],
            "tank-0003": ["tank-0004","tank-0016","tank-0017","tank-0006","tank-0009","tank-0001"],
            "tank-0004": ["tank-0005","tank-0012","tank-0013","tank-0017","tank-0001","tank-0007","tank-0008","tank-0009"],
            "tank-0005": ["tank-0006","tank-0012","tank-0010","tank-0017","tank-0018","tank-0009"],
            "tank-0006": ["tank-0007","tank-0008","tank-0000","tank-0012","tank-0016"],
            "tank-0007": ["tank-0008","tank-0016","tank-0012","tank-0011","tank-0019","tank-0003"],
            "tank-0008": ["tank-0009","tank-0010","tank-0011","tank-0014","tank-0002","tank-0013","tank-0018","tank-0015"],
            "tank-0009": ["tank-0010","tank-0019","tank-0001","tank-0006","tank-0007","tank-0011","tank-0016"],
            "tank-0010": ["tank-0011","tank-0003","tank-0006","tank-0014","tank-0018"],
            "tank-0011": ["tank-0012","tank-0004","tank-0014","tank-0019","tank-0015","tank-0017","tank-0005"],
            "tank-0012": ["tank-0013","tank-0000","tank-0018","tank-0003","tank-0014","tank-0016"],
            "tank-0013": ["tank-0014","tank-0001","tank-0003","tank-0010","tank-0019"],
            "tank-0014": ["tank-0015","tank-0003","tank-0001","tank-0017"],
            "tank-0015": ["tank-0016","tank-0004","tank-0002","tank-0017","tank-0018","tank-0007","tank-0006","tank-0005"],
            "tank-0016": ["tank-0017","tank-0002","tank-0014","tank-0013","tank-0010"],
            "tank-0017": ["tank-0018","tank-0006","tank-0013","tank-0008","tank-0009"],
            "tank-0018": ["tank-0019","tank-0006","tank-0009","tank-0014","tank-0004"],
            "tank-0019": ["tank-0000","tank-0008","tank-0015","tank-0001","tank-0012"],
        }

        # Step 1: fill each node with unique addresses
        self.log.info("=== Filling addrman with unique addresses per node ===")
        for i, node in enumerate(self.nodes):
            base = 100 + i
            for j in range(1000):
                a = f"{base}.{j >> 8}.{j % 256}.1"
                node.addpeeraddress(a, 8333)
            count = node.getaddrmaninfo()['all_networks']['total']
            self.log.info(f"  {node.tank}: addrman total={count}")

        # Step 2: inject dead addr into tank-0000 only
        self.log.info("=== Injecting dead addresses into tank-0000 ===")
        dead_addrs = ["1.2.3.{}".format(i) for i in range(1, 101)]
        for addr in dead_addrs:
            self.nodes[0].addpeeraddress(addr, 8333, False)
        count = self.nodes[0].getaddrmaninfo()['all_networks']['total']
        self.log.info(f"  tank-0000: addrman total={count}")

        # Step 3: advance mocktime 20 days BEFORE cycling
        future_time = int(time.time()) + (20 * 86400)
        self.log.info(f"=== Advancing mocktime 20 days to {future_time} ===")
        for node in self.nodes:
            node.setmocktime(future_time)
        sleep(5)

        # Step 4: first connection cycle
        self.log.info("=== First connection cycle ===")
        for node in self.nodes:
            for p in node.getpeerinfo():
                if p['connection_type'] == 'manual':
                    try:
                        node.disconnectnode(p['addr'])
                    except:
                        pass
        sleep(5)

        for node in self.nodes:
            for addr in addnode_lists[node.tank]:
                try:
                    node.addnode(addr, 'add')
                except:
                    pass
        sleep(30)

        # Step 5: verify reconnections and addrman growth
        self.log.info("=== Verifying reconnections ===")
        for node in self.nodes:
            manual = [p for p in node.getpeerinfo() if p['connection_type'] == 'manual']
            self.log.info(f"  {node.tank}: {len(manual)} manual peers reconnected")

        self.log.info("=== Addrman after first cycle ===")
        for node in self.nodes:
            total = node.getaddrmaninfo()['all_networks']['total']
            self.log.info(f"  {node.tank}: addrman total={total}")

        # Step 6: check dead addr ages BEFORE second cycle
        self.log.info("=== Dead addr age BEFORE second cycle ===")
        found_any = False
        for node in self.nodes:
            addrs = node.getnodeaddresses(0)
            match = [a for a in addrs if a['address'].startswith('1.2.3.')]
            if match:
                found_any = True
                for a in match:
                    age_days = (future_time - a['time']) / 86400
                    self.log.info(f"  {node.tank}: {a['address']} age={age_days:.1f} days timestamp={a['time']}")
        if not found_any:
            self.log.info("  no 1.2.3.x found on any node")


        # Step 7: second connection cycle
        self.log.info("=== Second connection cycle ===")
        for node in self.nodes:
            for p in node.getpeerinfo():
                if p['connection_type'] == 'manual':
                    try:
                        node.disconnectnode(p['addr'])
                    except:
                        pass
        sleep(5)

        for node in self.nodes:
            for addr in addnode_lists[node.tank]:
                try:
                    node.addnode(addr, 'add')
                except:
                    pass
        sleep(30)

        # Step 8: check dead addr ages AFTER second cycle
        self.log.info("=== Dead addr age AFTER second cycle ===")
        found_any = False
        for node in self.nodes:
            addrs = node.getnodeaddresses(0)
            match = [a for a in addrs if a['address'].startswith('1.2.3.')]
            if match:
                found_any = True
                for a in match:
                    age_days = (future_time - a['time']) / 86400
                    self.log.info(f"  {node.tank}: {a['address']} age={age_days:.1f} days timestamp={a['time']}")
        if not found_any:
            self.log.info("  no 1.2.3.x found on any node")

def main():
    ZombieAddr("").main()

if __name__ == "__main__":
    main()