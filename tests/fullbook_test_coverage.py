import json,unittest,math
from pathlib import Path
from formula_engine import run
BASE=Path(__file__).parent
load=lambda f:json.loads((BASE/f).read_text(encoding='utf8'))
# New inputs independent of all benchmark files; expected values calculated by hand.
CASES=[
('bit_rate',{'baud':[12,'kHz'],'bits_per_symbol':3},36000),
('bit_time',{'rate':[4,'Mbit/s']},0.25e-6),
('frame_time',{'payload':[37,'byte'],'overhead':[13,'byte'],'rate':[500,'kbit/s']},0.0008),
('prop_delay',{'length':[2,'km'],'speed':[2e8,'m/s']},1e-5),
('velocity_factor',{'epsilon':[4,'1']},.5),
('prop_dielectric',{'length':[300,'m'],'epsilon':[4,'1']},2e-6),
('prop_approx',{'length':[600,'m']},3e-6),
('total_delay',{'frame_time':[100,'us'],'propagation':[2,'us'],'other_delay':[1,'ms']},.001102),
('nyquist',{'bandwidth':[25,'kHz'],'levels':16},200000),
('shannon',{'bandwidth':[50,'kHz'],'snr_linear':[15,'1']},200000),
('snr_db_to_linear',{'snr_db':[20,'dB']},100),
('csma_cd',{'frame':[200,'bit'],'rate':[100,'Mbit/s'],'length':[100,'m'],'speed':[2e8,'m/s']},True),
('csma_ca',{'rate':[1,'Mbit/s'],'length':[100,'m'],'speed':[2e8,'m/s']},False),
('ber',{'errors':5,'total_bits':100000},.00005),
('residual_error',{'undetected_frames':2,'total_frames':1000000},.000002),
('mtbf',{'frame':[200,'bit'],'rate':[1,'kbit/s'],'residual':[.00001,'1']},20000),
('efficiency',{'payload_bits':8,'frame_bits':10,'ber':[.1,'1']},.27894275208),
('hamming_distance',{'a':'00101','b':'10110'},3),
('detectable_errors',{'distance':5},4),
('parity_even',{'data':'00101'},0),
('parity_odd',{'data':'00101'},1),
('parity_2d',{'rows':['10','11']},['101','110','011']),
('parity_2d_size',{'rows':3,'cols':5},24),
('crc_gf2',{'data':'0011','generator':'1011'},'101'),
('crc_check',{'data':'0011101','generator':'1011'},True),
('stuff_ones',{'data':'0111111','threshold':5},'01111101'),
('stuff_can',{'data':'000000'},'0000010'),
('lrc_modbus',{'data':[0x12,0x34,0x05]},'B5'),
('common_mode',{'offset':[1,'V'],'noise':[300,'mV'],'ground_diff':[-.2,'V']},1.1),
('rs485_load',{'devices':48,'per_device':[.25,'UL']},12),
('parallel_termination',{'resistance':[120,'Ω'],'count':2},60),
('mbp_current',{'stations':7,'per_station':[11,'mA'],'reserve':[9,'mA']},.086),
('uart_length',{'start':1,'data':8,'parity':1,'stop':1},11),
('modbus_ascii_chars',{'data_bytes':7},23),
('modbus_rtu_bytes',{'data_bytes':7},11),
('modbus_silence',{'bits_per_char':11,'rate':[19200,'bit/s']},38.5/19200),
('asi_cycle_example',{'exchanges':15,'bits_per_exchange':25,'bit_time':[6,'us']},.00225),
('poll_cycle',{'stations':5,'request_time':[100,'us'],'response_time':[200,'us'],'other_per_station':[20,'us'],'fixed_time':[50,'us']},.00165),
('ethernet_efficiency',{'contention':[2,'1'],'rate':[10,'Mbit/s'],'length':[100,'m'],'speed':[2e8,'m/s'],'frame':[1000,'bit']},1/1.02),
('ethernet_backoff_max',{'collisions':11},1023),
('ethernet_padding',{'payload_bytes':25},21),
('ethernet_frame',{'payload_bytes':70},88),
('can_frame_unstuffed',{'payload_bytes':3,'arbitration_bits':12},68),
('interbus_l2_bytes',{'payload_bytes':20},26),
('interbus_l1_bits',{'l2_bytes':26},338),
('ff_dll_bytes',{'user_bytes':20},32),
('asi_exchange',{'gap_bits':5,'bit_time':[6,'us']},.000156),
('bus_utilization',{'useful_time':[3,'ms'],'total_time':[4,'ms']},.75),
('address_space',{'bits':12},4096),
('encoding_4b5b',{'data_bits':24},30),
]
INVALID=[('frame_time',{'payload':[37,'byte'],'overhead':[13,'byte'],'rate':[0,'bit/s']}),('frame_time',{'payload':[37,'byte'],'overhead':[13,'byte'],'rate':[1,'Hz']}),('frame_time',{'payload':[37,'byte'],'overhead':[13,'byte'],'rate':['1,000','bit/s']}),('frame_time',{'payload':[37,'byte'],'overhead':[13,'byte'],'rate':[1,'mb/s']}),('nyquist',{'bandwidth':[25,'kHz'],'levels':1}),('nyquist',{'bandwidth':[25,'kHz'],'levels':16,'snr':[15,'1']}),('shannon',{'bandwidth':[50,'kHz'],'snr_linear':[15,'dB']}),('mtbf',{'frame':[200,'bit'],'rate':[1,'kbit/s'],'residual':[0,'1']}),('efficiency',{'payload_bits':11,'frame_bits':10,'ber':[.1,'1']}),('hamming_distance',{'a':'001','b':'1'}),('crc_gf2',{'data':'0011','generator':'100'}),('parity_2d',{'rows':['1','00']}),('lrc_modbus',{'data':[256]}),('ethernet_backoff_max',{'collisions':16}),('ethernet_frame',{'payload_bytes':1501}),('encoding_4b5b',{'data_bits':7}),('optical_critical_printed',{'n1':[1.5,'1'],'n2':[1.4,'1']}),('can_crc_polynomial',{})]
# Independent expected values, including standard CRC check vectors with explicit parameters.
CASES += [
('optical_critical_printed',{'n1':[1.5,'1'],'n2':[1.2,'1'],'acknowledge_printed_conflict':True},math.atan(1.25)),
('optical_critical_snell',{'n1':[1.5,'1'],'n2':[1.2,'1']},math.asin(.8)),
('optical_acceptance_printed',{'n1':[1.5,'1'],'n2':[1.4,'1'],'external_index':[1,'1']},math.asin(math.sqrt(.29))),
('optical_acceptance_general',{'n1':[1.5,'1'],'n2':[1.4,'1'],'external_index':[1.2,'1']},math.asin(math.sqrt(.29)/1.2)),
('can_crc_polynomial',{},'1100010110011001'),
('modbus_crc_polynomial',{},'1010000000000001'),
('ethernet_crc_polynomial',{},'100000100110000010001110110110111'),
('crc_code_8i',{'data_bytes':15},[128,120]),
('ethernet_collision_probability',{'collision_number':4},.015625),
('ethernet_collision_beb_capped',{'collision_number':12},2**-65),
('can_crc15_remainder',{'data':'1'},'100010110011001'),
('crc_reflected_bytes',{'data':list(b'123456789'),'width':16,'mask':0xA001,'initial':0xFFFF,'xorout':0},'4B37'),
('crc_reflected_bytes',{'data':list(b'123456789'),'width':32,'mask':0xEDB88320,'initial':0xFFFFFFFF,'xorout':0xFFFFFFFF},'CBF43926'),
('crc_ft2_check_byte',{'data':'00000001','parity_last':True},'00110101'),
('profibus_fdl_bytes',{'sd':1,'payload_bytes':0},6),
('profibus_fdl_bytes',{'sd':2,'payload_bytes':246},255),
('profibus_fdl_bytes',{'sd':3,'payload_bytes':8},14),
('profibus_fdl_bytes',{'sd':4,'payload_bytes':0},3),
('ff_physical_bytes',{'dll_bytes':32,'preamble_bytes':2},36),
('csma_cd_min_bits',{'rate':[100,'Mbit/s'],'length':[100,'m'],'speed':[2e8,'m/s']},101),
('csma_cd_max_length_bound',{'frame':[100,'bit'],'rate':[100,'Mbit/s'],'speed':[2e8,'m/s']},100.0),
('csma_ca_max_length_bound',{'rate':[1,'Mbit/s'],'speed':[2e8,'m/s']},100.0),
('modbus_ascii_wire_bits',{'data_bytes':7},230),
('modbus_rtu_wire_bits',{'data_bytes':7},121),
('parity_2d_syndrome',{'rows':['001','110','011']},{'odd_rows':[0],'odd_columns':[0]}),
('rs485_max_devices',{'limit':[32,'UL'],'per_device':[.5,'UL']},64),
('mbp_station_current_bound',{'limit':[110,'mA'],'reserve':[9,'mA'],'per_station':[10,'mA']},10),
]
INVALID = [c for c in INVALID if c[0]!='can_crc_polynomial']+[
('optical_critical_printed',{'n1':[1.5,'1'],'n2':[1.2,'1'],'acknowledge_printed_conflict':False}),
('optical_acceptance_printed',{'n1':[1.5,'1'],'n2':[1.4,'1'],'external_index':[1.2,'1']}),
('optical_acceptance_general',{'n1':[2,'1'],'n2':[1,'1'],'external_index':[1,'1']}),
('optical_critical_snell',{'n1':[1.4,'1'],'n2':[1.5,'1']}),
('crc_code_8i',{'data_bytes':16}),
('crc_ft2_check_byte',{'data':'1','parity_last':True}),
('crc_reflected_bytes',{'data':[256],'width':16,'mask':0xA001,'initial':0xFFFF,'xorout':0}),
('crc_reflected_bytes',{'data':[1],'width':16,'mask':0x10000,'initial':0xFFFF,'xorout':0}),
('ethernet_collision_probability',{'collision_number':12}),
('ethernet_collision_beb_capped',{'collision_number':17}),
('profibus_fdl_bytes',{'sd':3,'payload_bytes':7}),
('profibus_fdl_bytes',{'sd':2,'payload_bytes':247}),
('ff_physical_bytes',{'dll_bytes':32,'preamble_bytes':0}),
('mbp_station_current_bound',{'limit':[5,'mA'],'reserve':[9,'mA'],'per_station':[10,'mA']}),
]
CASES += [
('common_mode_average',{'va':[3,'V'],'vb':[-1,'V']},1.0),
('differential_voltage',{'va':[3,'V'],'vb':[-1,'V']},4.0),
('termination_current',{'voltage':[1.5,'V'],'resistance':[60,'ohm']},.025),
('router_addresses',{'networks':7},7),
('hdlc_frame_unstuffed',{'address_bits':8,'data_bits':80,'fcs_bits':16},128),
('destuff_ones',{'data':'01111101','threshold':5},'0111111'),
('destuff_can',{'data':'0000010'},'000000'),
('minimum_bits_for_symbols',{'symbols':257},9),
('book_information_bits',{'quantity':[2,'1'],'power':1},2048.0),
]
INVALID += [('destuff_can',{'data':'000000'}),('destuff_ones',{'data':'11111','threshold':5}),('hdlc_frame_unstuffed',{'address_bits':12,'data_bits':8,'fcs_bits':16}),('book_information_bits',{'quantity':[.1,'1'],'power':0})]
class Tests(unittest.TestCase):
 def test_every_reference_has_case(self):
  self.assertEqual({c[0] for c in CASES},{r['id'] for r in load('formula_registry.json') if r['status']=='reference_tested'})
 def test_formula_cases(self):
  for fid,inputs,expected in CASES:
   with self.subTest(formula=fid):
    got=run(fid,inputs)
    self.assertFalse(got['automatic_answer_allowed'])
    if type(expected) is float:self.assertTrue(math.isclose(got['value'],expected,rel_tol=1e-10,abs_tol=1e-12),(got,expected))
    else:self.assertEqual(got['value'],expected)
 def test_reject_invalid(self):
  for fid,inputs in INVALID:
   with self.subTest(formula=fid):
    with self.assertRaises(ValueError):run(fid,inputs)
 def test_units_and_bit_preservation(self):
  base={'payload':[1,'byte'],'overhead':[0,'bit']}
  self.assertEqual(run('frame_time',{**base,'rate':[1,'MB/s']})['value'],1e-6)
  self.assertEqual(run('frame_time',{**base,'rate':[1,'Mb/s']})['value'],8e-6)
  self.assertEqual(run('stuff_can',{'data':'00101'})['value'],'00101')
 def test_frame_boundary_and_collision_strict(self):
  self.assertFalse(run('csma_cd',{'frame':[100,'bit'],'rate':[100,'Mbit/s'],'length':[100,'m'],'speed':[2e8,'m/s']})['value'])
  self.assertEqual(run('ethernet_frame',{'payload_bytes':0})['value'],64)
 def test_inventory(self):
  pages=load('page_inventory.json'); self.assertEqual([x['pdf_page'] for x in pages],list(range(1,272)))
  self.assertTrue(all(x['render_ok'] for x in pages));self.assertTrue(all(x['block_ids'] for x in pages[15:269]))
  blocks={r['block_id']:r for r in map(json.loads,(BASE/'source_blocks.jsonl').read_text().splitlines())};self.assertEqual(len(blocks),1630)
  tables=load('table_inventory.json'); self.assertEqual(len(tables),54)
  expected={f'{c}.{i}' for c,n in [(2,7),(3,2),(4,12),(5,2)] for i in range(1,n+1)}
  self.assertEqual({t['number'] for t in tables if t['number']},expected)
  self.assertTrue(all(len(set(t['row_widths']))==1 for t in tables))
  figures=load('diagram_inventory.json'); expected={f'{c}.{i}' for c,n in [(1,2),(2,45),(3,28),(4,47),(5,3)] for i in range(1,n+1)}
  self.assertEqual({f['number'] for f in figures if f['number']},expected)
  self.assertEqual(len(figures),187)
  for name in ['formula_inventory.json','formula_registry.json','table_inventory.json','diagram_inventory.json','fact_bank.json','protocol_bank.json']:
   for r in load(name):
    self.assertFalse(r['automatic_answer_allowed']); self.assertTrue(all(1<=p<=271 for p in r['source']['pdf_pages']))
    self.assertTrue(all(b in blocks for b in r['source'].get('block_ids',[])))
  self.assertTrue(all(r['registry_matches'] for r in load('formula_inventory.json') if r['kind']=='display_formula'))
  tmap={t['id']:t for t in tables}
  for f in load('fact_bank.json'):
   c=f['table_cell']
   if c:self.assertEqual(f['value'],tmap[c['table_id']]['rows'][c['row_index_0based']][c['column_index_0based']])
if __name__=='__main__':unittest.main(verbosity=2)
