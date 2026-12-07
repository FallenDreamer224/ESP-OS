import struct,zlib
import numpy as np
import pytest
from desktop.neural_model import Model,create_model,activate,shift
from desktop.neural_training import dataset,train,split_data

def test_dense_bias_normalization_golden():
 m=create_model([2,2],['linear']);m.weights=[np.array([[2,-1],[-3,4]],np.float32)];m.biases=[np.array([.5,-.25],np.float32)];m.mean=np.array([1,-1],np.float32);m.inverse=np.array([2,.5],np.float32)
 assert np.array_equal(m.predict([2,3]),[2.5,1.75])

@pytest.mark.parametrize('value,bits,expected',[(1,-1,1),(-1,-1,-1),(3,-1,2),(-3,-1,-2),(127,1,127),(-127,1,-127),(2,-3,0)])
def test_defined_rounding_and_saturation(value,bits,expected):assert shift(value,bits,127)==expected

@pytest.mark.parametrize('activation',range(6))
def test_activation_zero(activation):
 expected=[0,0,0,.5,0,.5][activation];assert np.allclose(activate(np.array([0,0],np.float32),activation),expected)

@pytest.mark.parametrize('mode',range(3))
def test_model_round_trip_all_layers(mode):
 m=create_model([3,5,2],['leaky_relu','linear']);x=np.array([.3,-.2,.7],np.float32)
 if mode:m=m.quantized(mode,np.array([x,-x]))
 n=Model.decode(m.encode());assert all(np.array_equal(a,b) for a,b in zip(m.raw_trace(x),n.raw_trace(x)))

@pytest.mark.parametrize('offset,fmt,value',[(4,'H',9),(28,'H',7),(24,'H',0),(32,'B',9),(76,'I',0),(68+4,'B',8)])
def test_model_rejects_corrupt_metadata_even_with_new_crc(offset,fmt,value):
 raw=bytearray(create_model([2,2],['linear']).encode());struct.pack_into('<'+fmt,raw,offset,value);struct.pack_into('<I',raw,12,0);struct.pack_into('<I',raw,12,zlib.crc32(raw))
 with pytest.raises((ValueError,UnicodeError)):Model.decode(bytes(raw))

def test_nonfinite_rejection():
 m=create_model([2,2],['linear']);m.weights[0][0,0]=np.nan
 with pytest.raises(ValueError):m.encode()

def test_quantized_operator_rejection():
 m=create_model([2,2],['sigmoid'])
 with pytest.raises(ValueError):m.quantized(1,np.zeros((2,2),np.float32))

def test_training_reproducible_and_cancel():
 d=dataset('XOR');a=train(create_model([2,8,2],['relu','linear'],seed=11),d,epochs=80,seed=9);b=train(create_model([2,8,2],['relu','linear'],seed=11),d,epochs=80,seed=9)
 assert a['model'].encode()==b['model'].encode();assert a['test']['accuracy']>=.95
 c=train(create_model([2,2],['linear']),d,cancel=lambda:True);assert c['cancelled'] and not c['history']

def test_split_training_statistics_exclude_test_rows():
 d=dataset('Geometry');a=split_data(d,1);b=split_data(d,1);assert all(np.array_equal(x[0],y[0]) for x,y in zip(a,b));assert sum(len(x[0]) for x in a)==len(d['x'])


def test_csv_text_labels_and_column_selection(tmp_path):
 from desktop.neural_training import import_dataset
 p=tmp_path/'labels.csv';p.write_text('feature1,feature2,target\n'+''.join(f'{i},{i/10},{"cat" if i%2 else "dog"}\n' for i in range(20)))
 d=import_dataset(p,[0,1],[2]);assert d['x'].shape==(20,2) and d['labels']==['cat','dog'];assert set(d['y'])=={0,1}

def test_numpy_object_dataset_rejected(tmp_path):
 from desktop.neural_training import import_dataset
 p=tmp_path/'objects.npy';np.save(p,np.array([['unsafe']],dtype=object))
 with pytest.raises(ValueError):import_dataset(p,[0],[1])


@pytest.mark.parametrize('activation',['linear','relu','leaky_relu','sigmoid','tanh'])
def test_backprop_sgd_agrees_with_independent_finite_difference(activation):
 from desktop.neural_training import metrics
 x=np.linspace(-1,1,20,dtype=np.float32)[:,None];y=(x*x*.2).astype(np.float32);data={'x':x,'y':y,'task':'regression'};m=create_model([1,1],[activation]);m.weights[0][:]=.25;m.biases[0][:]=.17
 tx,ty=split_data(data,37)[0];old=float(m.weights[0][0,0]);epsilon=.001
 m.weights[0][0,0]=old+epsilon;plus=metrics(m,tx,ty,'regression')['loss'];m.weights[0][0,0]=old-epsilon;minus=metrics(m,tx,ty,'regression')['loss'];m.weights[0][0,0]=old
 numerical=(plus-minus)/(2*epsilon);r=train(m,data,epochs=1,rate=.001,batch=32,optimizer='SGD',seed=37,normalize=False);actual=(old-float(r['model'].weights[0][0,0]))/.001
 assert abs(actual-numerical)<.002

@pytest.mark.parametrize('activation',['sigmoid','tanh'])
def test_clipped_activation_has_zero_outside_gradient(activation):
 x=np.full((20,1),1000,np.float32);y=np.zeros((20,1),np.float32);m=create_model([1,1],[activation]);m.weights[0][:]=1;m.biases[0][:]=0
 r=train(m,{'x':x,'y':y,'task':'regression'},epochs=1,rate=.1,batch=32,optimizer='SGD',normalize=False)
 assert r['model'].weights[0][0,0]==1 and r['model'].biases[0][0]==0
